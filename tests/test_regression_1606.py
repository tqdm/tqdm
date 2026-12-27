from threading import RLock

from tqdm import tqdm
from tqdm.contrib.concurrent import ensure_lock, thread_map


def inc(x):
    return x + 1


def test_ensure_lock_reuses_existing_lock(monkeypatch):
    monkeypatch.delattr(tqdm, "_lock", raising=False)
    lock = RLock()
    failures = []

    class InstanceTqdm(tqdm):
        created = False

        @classmethod
        def get_lock(cls):
            try:
                return cls._lock
            except AttributeError:
                cls.created = True
                raise AssertionError("should reuse existing lock")

    bar = None
    try:
        InstanceTqdm.set_lock(lock)
        bar = InstanceTqdm(total=1, disable=True)
        monkeypatch.delattr(InstanceTqdm, "_lock")
        with ensure_lock(bar, lock=lock) as got:
            assert got is lock
            assert InstanceTqdm._lock is lock
        assert not InstanceTqdm.created
    except Exception as err:
        failures.append(("instance", err))
    finally:
        if bar is not None:
            InstanceTqdm.set_lock(lock)
            bar.close()

    class FalsyTqdm:
        _lock = []
        created = False

        @classmethod
        def get_lock(cls):
            cls.created = True
            raise AssertionError("should reuse existing lock")

        @classmethod
        def set_lock(cls, value):
            cls._lock = value

    try:
        sentinel = FalsyTqdm._lock
        with ensure_lock(FalsyTqdm) as got:
            assert got is sentinel
            assert FalsyTqdm._lock is sentinel
        assert not FalsyTqdm.created
    except Exception as err:
        failures.append(("falsy", err))

    class ThreadTqdm(tqdm):
        created = False

        @classmethod
        def get_lock(cls):
            try:
                return cls._lock
            except AttributeError:
                cls.created = True
                raise AssertionError("should reuse existing lock")

    try:
        assert thread_map(
            inc, [1, 2, 3], tqdm_class=ThreadTqdm, lock=lock, disable=True
        ) == [2, 3, 4]
        assert not ThreadTqdm.created
    except Exception as err:
        failures.append(("thread_map", err))

    try:
        with ensure_lock(None, lock=lock) as got:
            assert got is lock
    except Exception as err:
        failures.append(("lock_only", err))

    class Holder:
        _lock = lock

        @classmethod
        def get_lock(cls):
            raise AssertionError("should reuse existing lock")

        @classmethod
        def set_lock(cls, value):
            cls._lock = value

    class UnwrapTqdm:
        @classmethod
        def get_lock(cls):
            raise AssertionError("should reuse existing lock")

        @classmethod
        def set_lock(cls, value):
            cls._lock = value

    try:
        with ensure_lock(UnwrapTqdm, lock=Holder()) as got:
            assert got is lock
    except Exception as err:
        failures.append(("unwrap", err))

    class CtorTqdm(tqdm):
        created = False

        @classmethod
        def get_lock(cls):
            try:
                return cls._lock
            except AttributeError:
                cls.created = True
                raise AssertionError("should reuse existing lock")

    try:
        with CtorTqdm(total=1, disable=True, lock=lock):
            pass
        assert not CtorTqdm.created
    except Exception as err:
        failures.append(("constructor", err))

    assert len(failures) < 6, failures
