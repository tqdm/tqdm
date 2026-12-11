import atexit
from concurrent.futures import ThreadPoolExecutor
from io import StringIO
from threading import Barrier, Event, RLock, Thread, current_thread
from time import sleep, time

from pytest import fixture, importorskip

from tqdm import TMonitor, tqdm, trange


class Time:
    """Fake time class providing an offset"""
    offset = 0

    @classmethod
    def reset(cls):
        """zeroes internal offset"""
        cls.offset = 0

    @classmethod
    def time(cls):
        """time.time() + offset"""
        return time() + cls.offset

    @staticmethod
    def sleep(dur):
        """identical to time.sleep()"""
        sleep(dur)

    @classmethod
    def fake_sleep(cls, dur):
        """adds `dur` to internal offset"""
        cls.offset += dur
        sleep(0.000001)  # sleep to allow interrupt (instead of pass)


class FakeEvent(Event):
    """patched `threading.Event` where `wait()` uses `Time.fake_sleep()`"""
    def wait(self, timeout=None):
        """uses Time.fake_sleep"""
        if timeout is not None:
            Time.fake_sleep(timeout)
        return self.is_set()


def _monitor_pretest_posttest():
    """Assert no instances remain, then tear down `tqdm.monitor`"""
    if tqdm.monitor:
        assert not tqdm.monitor.get_instances()
        tqdm.monitor.exit()
        del tqdm.monitor
        tqdm.monitor = None


@fixture
def fake_sleep():
    """Temporarily makes TMonitor use `Time.fake_sleep`"""
    TMonitor._test['time'] = Time.time
    TMonitor._test['Event'] = FakeEvent
    _monitor_pretest_posttest()
    yield Time
    tqdm.monitor_interval = 10  # check class var deleted if no instance left
    _monitor_pretest_posttest()
    TMonitor._test.pop('Event')
    TMonitor._test.pop('time')


def cpu_timify(t, timer=Time):
    """Force tqdm to use the specified timer instead of system-wide time"""
    t._time = timer.time
    t._sleep = timer.fake_sleep
    t.start_t = t.last_print_t = t._time()
    return timer


class FakeTqdm:
    _instances = set()
    get_lock = tqdm.get_lock


def dummy_func(x):
    return x + 1


def incr_bar(x):
    for _ in trange(x, lock_args=(False,)):
        pass
    return dummy_func(x)


def test_monitor_thread(fake_sleep):
    monitor = TMonitor(FakeTqdm, 10)
    # Test if alive, then killed
    assert monitor.report()
    monitor.exit()
    assert not monitor.report()
    assert not monitor.is_alive()
    del monitor


def test_monitoring_and_cleanup(fake_sleep):
    """Test for stalled tqdm instance and monitor deletion"""
    # Note: should fix miniters for these tests, else with dynamic_miniters
    # it's too complicated to handle with monitoring update and maxinterval...
    maxinterval = tqdm.monitor_interval
    assert maxinterval == 10
    total = 1000

    with tqdm(total=total, miniters=500, mininterval=0.1, maxinterval=maxinterval) as t:
        cpu_timify(t, Time)
        # Do a lot of iterations in a small timeframe
        # (smaller than monitor interval)
        Time.fake_sleep(maxinterval / 10)  # monitor won't wake up
        t.update(500)
        # check that our fixed miniters is still there
        assert t.miniters <= 500  # TODO: should really be == 500
        # Then do 1 it after monitor interval, so that monitor kicks in
        Time.fake_sleep(maxinterval)
        t.update(1)
        # Wait for the monitor to get out of sleep's loop and update tqdm.
        timeend = Time.time()
        while not (t.monitor.woken >= timeend and t.miniters == 1):
            Time.fake_sleep(1)  # Force awake up if it woken too soon
        assert t.miniters == 1  # check that monitor corrected miniters
        # Note: at this point, there may be a race condition: monitor saved
        # current woken time but Time.sleep() happen just before monitor
        # sleep. To fix that, either sleep here or increase time in a loop
        # to ensure that monitor wakes up at some point.

        # Try again but already at miniters = 1 so nothing will be done
        Time.fake_sleep(maxinterval)
        t.update(2)
        timeend = Time.time()
        while t.monitor.woken < timeend:
            Time.fake_sleep(1)  # Force awake if it woken too soon
        # Wait for the monitor to get out of sleep's loop and update
        # tqdm
        assert t.miniters == 1  # check that monitor corrected miniters


def test_monitoring_multi(fake_sleep):
    """Test on multiple bars, one not needing miniters adjustment"""
    # Note: should fix miniters for these tests, else with dynamic_miniters
    # it's too complicated to handle with monitoring update and maxinterval...
    maxinterval = tqdm.monitor_interval
    assert maxinterval == 10
    total = 1000

    with tqdm(total=total, miniters=500, mininterval=0.1, maxinterval=maxinterval) as t1:
        # Set high maxinterval for t2 so monitor does not need to adjust it
        with tqdm(total=total, miniters=500, mininterval=0.1, maxinterval=1E5) as t2:
            cpu_timify(t1, Time)
            cpu_timify(t2, Time)
            # Do a lot of iterations in a small timeframe
            Time.fake_sleep(maxinterval / 10)
            t1.update(500)
            t2.update(500)
            assert t1.miniters <= 500  # TODO: should really be == 500
            assert t2.miniters == 500
            # Then do 1 it after monitor interval, so that monitor kicks in
            Time.fake_sleep(maxinterval)
            t1.update(1)
            t2.update(1)
            # Wait for the monitor to get out of sleep and update tqdm
            timeend = Time.time()
            while not (t1.monitor.woken >= timeend and t1.miniters == 1):
                Time.fake_sleep(1)
            assert t1.miniters == 1  # check that monitor corrected miniters
            assert t2.miniters == 500  # check that t2 was not adjusted


def test_imap():
    pool = importorskip('multiprocessing').Pool()
    res = list(tqdm(pool.imap(dummy_func, range(100)), disable=True))
    pool.close()
    assert res[-1] == 100


def test_threadpool(thread_lock):
    ThreadPoolExecutor = importorskip('concurrent.futures').ThreadPoolExecutor

    with ThreadPoolExecutor(8) as pool:
        res = list(tqdm(pool.map(incr_bar, range(100)), disable=True))
    assert sum(res) == sum(range(1, 101))


def test_monitor_atexit_does_not_deadlock_on_stuck_get_lock():
    # Scenario: another lock holder (in a dead fork) blocks the monitor's
    # `self.tqdm_cls.get_lock()`.
    # The monitor thread's `was_killed.wait()` is insufficient to unblock.
    captured = []
    real_register = atexit.register

    def capture(fn, *a, **k):
        captured.append((fn, a, k))
        return fn

    monitor_in_acquire = Event()

    class SignallingLock:
        """
        RLock wrapper signalling on first non-setup-thread `acquire`.
        Used to detect (via `Event.wait`) that the monitor thread reached
        the blocking `acquire` call without sleeping/polling.
        """
        def __init__(self):
            self._inner = RLock()
            self._setup_thread = current_thread()

        def acquire(self, *a, **k):
            if current_thread() is not self._setup_thread:
                monitor_in_acquire.set()
            return self._inner.acquire(*a, **k)

        def release(self):
            return self._inner.release()

        def __enter__(self):
            self.acquire()
            return self

        def __exit__(self, *exc):
            self.release()

    blocking_lock = SignallingLock()
    blocking_lock.acquire()  # held by setup thread; SignallingLock skips signal
    monitor = None
    try:
        class StuckTqdm:
            _instances = set()

            @classmethod
            def get_lock(cls):
                return blocking_lock

        atexit.register = capture
        try:
            monitor = TMonitor(StuckTqdm, 0.001)  # tiny sleep_interval
        finally:
            atexit.register = real_register

        # Wait deterministically for the monitor thread to reach the
        # blocking `self.tqdm_cls.get_lock().acquire()` call.
        assert monitor_in_acquire.wait(timeout=2.0), (
            "monitor did not reach tqdm_cls.get_lock().acquire() within 2s"
        )
        assert captured, "TMonitor.__init__ should have registered an atexit handler"

        # Invoke the captured handler on a daemon helper thread so the
        # test runner is not blocked if the assertion fails.
        fn, args, kwargs = captured[0]
        helper = Thread(target=fn, args=args, kwargs=kwargs, daemon=True)
        helper.start()
        helper.join(timeout=2.0)
        assert not helper.is_alive(), (
            "atexit handler did not return within 2s — it appears to be "
            "joining a monitor thread blocked on tqdm_cls.get_lock(). "
            "Daemon thread should not be joined from atexit."
        )
    finally:
        # Release the blocking lock so the monitor thread can finish.
        blocking_lock.release()
        if monitor is not None:
            monitor.was_killed.set()
            monitor.join(timeout=2.0)


def test_decr_instances_skips_uninitialized_instance():
    """`_decr_instances` skips mid-`__init__` and `gui=True` overflow bars."""
    closing_bar = tqdm(total=1, file=StringIO(), nrows=20)
    gui_bar = tqdm(total=1, file=StringIO(), nrows=20, gui=True)
    ready_overflow_bar = tqdm(total=1, file=StringIO(), nrows=20)
    partial_bar = object.__new__(tqdm)
    partial_bar.fp = StringIO()
    partial_bar.gui = False
    partial_bar.disable = False
    partial_bar.nrows = 20
    partial_bar.pos = 19
    try:
        with tqdm.get_lock():
            closing_bar.pos = 0
            gui_bar.pos = 20
            ready_overflow_bar.pos = 21
            tqdm._instances.add(partial_bar)

        closing_bar.close()

        assert partial_bar.pos == 19
        assert gui_bar.pos == 20
        assert ready_overflow_bar.pos == 0
    finally:
        partial_bar.disable = True
        with tqdm.get_lock():
            tqdm._instances.discard(partial_bar)
        ready_overflow_bar.close()
        gui_bar.close()
        closing_bar.close()


def test_concurrent_create_and_close_overflow_bars():
    """Concurrent bar creation/closure past `nrows` does not raise."""
    num_threads = 32
    barrier = Barrier(num_threads)

    def worker():
        barrier.wait()
        for _ in range(40):
            for _ in tqdm(range(1), file=StringIO(), mininterval=0, miniters=1):
                pass

    with ThreadPoolExecutor(max_workers=num_threads) as executor:
        tasks = [executor.submit(worker) for _ in range(num_threads)]
        for task in tasks:
            task.result()
