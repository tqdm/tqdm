import sys
from io import StringIO
from threading import Event, Thread

from pytest import mark, skip, warns

from tqdm import TqdmWarning
from tqdm.contrib import concurrent
from tqdm.contrib.concurrent import interpreter_map, process_map, thread_map


def dummy_func(x):
    return x + 1


def test_ensure_lock_thread_safety(monkeypatch):
    """Live bars must keep their class lock when a concurrent map exits (#1648)."""
    from tqdm.auto import tqdm as tqdm_auto
    from tqdm.contrib.concurrent import ensure_lock

    for cls in tqdm_auto.__mro__:
        if '_lock' in vars(cls):
            monkeypatch.delattr(cls, '_lock')

    first_in, second_in, first_out = Event(), Event(), Event()
    errors = []

    def first():
        try:
            with ensure_lock(tqdm_auto):
                first_in.set()
                assert second_in.wait(5)
        except Exception as err:
            errors.append(err)
        finally:
            first_out.set()

    def second():
        try:
            assert first_in.wait(5)
            with ensure_lock(tqdm_auto):
                bar = tqdm_auto(total=2, file=StringIO())
                second_in.set()
                assert first_out.wait(5)
                bar.update(1)
                bar.close()
        except Exception as err:
            errors.append(err)

    threads = [Thread(target=first), Thread(target=second)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(10)
    assert not any(thread.is_alive() for thread in threads)
    assert not errors
    assert hasattr(tqdm_auto, '_lock')


def test_ensure_lock_explicit_removal(monkeypatch):
    """A caller-supplied lock is still removed on exit when unchanged (#1648)."""
    from threading import RLock

    from tqdm.auto import tqdm as tqdm_auto
    from tqdm.contrib.concurrent import ensure_lock

    for cls in tqdm_auto.__mro__:
        if '_lock' in vars(cls):
            monkeypatch.delattr(cls, '_lock')

    lock = RLock()
    with ensure_lock(tqdm_auto, lock=lock) as installed:
        assert installed is lock
        assert tqdm_auto.get_lock() is lock
    assert '_lock' not in vars(tqdm_auto)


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
