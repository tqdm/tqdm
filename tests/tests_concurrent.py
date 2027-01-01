import sys

from pytest import mark, skip, warns

from tqdm import TqdmWarning
from tqdm.contrib import concurrent
from tqdm.contrib.concurrent import interpreter_map, process_map, thread_map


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


def test_ensure_lock_overlapping_contexts():
    """Overlapping `ensure_lock` contexts must not corrupt the class lock (#2076)"""
    from threading import Event, RLock, Thread

    from tqdm.auto import tqdm as tqdm_auto
    from tqdm.contrib.concurrent import ensure_lock

    original = tqdm_auto.get_lock()
    lock_a, lock_b = RLock(), RLock()
    a_entered, b_entered, a_exited = Event(), Event(), Event()
    seen = {}

    def thread_a():
        with ensure_lock(tqdm_auto, lock=lock_a) as yielded:
            seen["a"] = yielded
            a_entered.set()
            assert b_entered.wait(10)
        a_exited.set()

    def thread_b():
        assert a_entered.wait(10)
        with ensure_lock(tqdm_auto, lock=lock_b) as yielded:
            seen["b"] = yielded
            b_entered.set()
            assert a_exited.wait(10)
            seen["during_b"] = tqdm_auto._lock
        seen["after_b"] = tqdm_auto._lock

    threads = [Thread(target=thread_a), Thread(target=thread_b)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()

    assert seen["a"] is lock_a
    assert seen["b"] is lock_b
    # the inner context keeps its own lock even after the outer one exits
    assert seen["during_b"] is lock_b
    # and the original lock is restored once every context has exited
    assert seen["after_b"] is original


def test_ensure_lock_restores_on_exception():
    """`ensure_lock` must restore the previous lock when the body raises"""
    from threading import RLock

    from tqdm.auto import tqdm as tqdm_auto
    from tqdm.contrib.concurrent import ensure_lock

    original = tqdm_auto.get_lock()
    lock = RLock()
    try:
        with ensure_lock(tqdm_auto, lock=lock):
            assert tqdm_auto._lock is lock
            raise RuntimeError('boom')
    except RuntimeError:
        pass
    assert tqdm_auto._lock is original
