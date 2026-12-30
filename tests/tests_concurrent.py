import sys
import threading

from pytest import mark, raises, skip, warns

from tqdm import TqdmWarning
from tqdm.contrib import concurrent
from tqdm.contrib.concurrent import ensure_lock, interpreter_map, process_map, thread_map


def dummy_func(x):
    return x + 1


def test_min_map_len():
    assert concurrent._min_map_len([]) == 0
    assert concurrent._min_map_len([(i for i in range(9))]) == 0
    assert concurrent._min_map_len([(i for i in range(9)), range(5)]) == 5


@mark.parametrize("mapper", [interpreter_map, process_map, thread_map])
def test_concurrent_map(mapper, caperr):
    a = range(9)
    b = [i + 1 for i in a]
    try:
        assert mapper(dummy_func, a, miniters=1) == b
    except ImportError as err:
        skip(str(err))
    err = caperr()
    assert '0/9' in err


@mark.parametrize("mapper", [interpreter_map, process_map, thread_map])
def test_concurrent_map_unknown_len(mapper, caperr):
    b = [i + 1 for i in range(9)]
    try:
        assert mapper(dummy_func, (i for i in range(9))) == b
    except ImportError as err:
        skip(str(err))
    err = caperr()
    assert '9it [' in err


def check_lock(args):
    """Check that another interpreter cannot acquire a held tqdm lock"""
    from os.path import exists
    from time import sleep

    from tqdm.auto import tqdm

    held, checked, result, role = args
    assert tqdm.monitor_interval == 0
    lock = tqdm.get_lock()
    if role == 'holder':
        with lock, lock:  # also check that the lock is reentrant
            with open(held, 'w'):
                pass
            while not exists(checked):
                sleep(0.01)
    else:
        while not exists(held):
            sleep(0.01)
        acquired = lock.acquire(False)
        if acquired:
            lock.release()
        with open(result, 'w') as result_file:
            result_file.write(str(acquired))
        with open(checked, 'w'):
            pass
    return role


@mark.skipif(sys.version_info < (3, 14), reason="requires Python 3.14+")
def test_interpreter_map_lock(tmp_path):
    """Test interpreter workers share tqdm's write lock"""
    held = str(tmp_path / 'held')
    checked = str(tmp_path / 'checked')
    result = tmp_path / 'result'
    roles = ['holder', 'contender']
    args = [(held, checked, str(result), role) for role in roles]
    try:
        assert interpreter_map(check_lock, args, max_workers=2, disable=True) == roles
    except ImportError as err:
        skip(str(err))
    assert result.read_text() == 'False'


@mark.parametrize("iterables,should_warn", [([], False), (['x'], False), ([()], False),
                                            (['x', ()], False), (['x' * 1001], True),
                                            (['x' * 100, ('x',) * 1001], False),
                                            (['x' * 1001, ('x',) * 100], False),
                                            (['x' * 1001, ('x',) * 1001], True)])
def test_chunksize_warning(iterables, should_warn, monkeypatch):
    monkeypatch.setattr(concurrent, '_executor_map', lambda *_, **__: None)
    if should_warn:
        with warns(TqdmWarning):
            process_map(dummy_func, *iterables)
    else:
        process_map(dummy_func, *iterables)


def test_ensure_lock_overlapping_threads():
    """Overlapping ensure_lock contexts restore the active/base lock safely."""
    class DummyTqdm:
        _lock = threading.RLock()

        @classmethod
        def get_lock(cls):
            return cls._lock

        @classmethod
        def set_lock(cls, lock):
            cls._lock = lock

    original = DummyTqdm._lock
    lock_a = threading.RLock()
    lock_b = threading.RLock()
    a_entered = threading.Event()
    b_entered = threading.Event()
    a_restored = threading.Event()
    results = {}

    def thread_a():
        with ensure_lock(DummyTqdm, lock=lock_a) as yielded:
            results['a_yielded'] = yielded
            a_entered.set()
            assert b_entered.wait(5)
        a_restored.set()

    def thread_b():
        assert a_entered.wait(5)
        with ensure_lock(DummyTqdm, lock=lock_b) as yielded:
            results['b_yielded'] = yielded
            b_entered.set()
            assert a_restored.wait(5)
            results['during_b'] = DummyTqdm._lock
        results['after_b'] = DummyTqdm._lock

    ta = threading.Thread(target=thread_a)
    tb = threading.Thread(target=thread_b)
    ta.start()
    tb.start()
    ta.join()
    tb.join()

    assert results['a_yielded'] is lock_a
    assert results['b_yielded'] is lock_b
    assert results['during_b'] is lock_b
    assert results['after_b'] is original
    assert DummyTqdm not in concurrent._LOCK_STATES


def test_ensure_lock_restores_on_exception():
    class DummyTqdm:
        _lock = threading.RLock()

        @classmethod
        def get_lock(cls):
            return cls._lock

        @classmethod
        def set_lock(cls, lock):
            cls._lock = lock

    original = DummyTqdm._lock
    temp = threading.RLock()
    with raises(RuntimeError, match="boom"):
        with ensure_lock(DummyTqdm, lock=temp):
            assert DummyTqdm._lock is temp
            raise RuntimeError("boom")

    assert DummyTqdm._lock is original
    assert DummyTqdm not in concurrent._LOCK_STATES


def test_ensure_lock_nested_without_initial_lock():
    class DummyTqdm:
        @classmethod
        def get_lock(cls):
            if not hasattr(cls, '_lock'):
                cls._lock = threading.RLock()
            return cls._lock

        @classmethod
        def set_lock(cls, lock):
            cls._lock = lock

    lock_a = threading.RLock()
    lock_b = threading.RLock()
    with ensure_lock(DummyTqdm, lock=lock_a):
        assert DummyTqdm._lock is lock_a
        with ensure_lock(DummyTqdm, lock=lock_b):
            assert DummyTqdm._lock is lock_b
        assert DummyTqdm._lock is lock_a

    assert not hasattr(DummyTqdm, '_lock')
    assert DummyTqdm not in concurrent._LOCK_STATES
