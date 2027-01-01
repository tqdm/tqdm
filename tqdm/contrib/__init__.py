"""
Thin wrappers around common functions.

Subpackages contain potentially unstable extensions.
"""
from warnings import warn

from ..auto import tqdm as tqdm_auto
from ..std import TqdmDeprecationWarning, tqdm
from ..utils import ObjectWrapper

__author__ = {"github.com/": ["casperdcl"]}
__all__ = ['tenumerate', 'tzip', 'tmap']


class DummyTqdmFile(ObjectWrapper):
    """Dummy file-like that will write to tqdm"""

    def __init__(self, wrapped):
        super().__init__(wrapped)
        self.wrapper_setattr("_buf", [])
        self.wrapper_setattr("_pending_lines", False)

    def write(self, x, nolock=False):
        nl = b"\n" if isinstance(x, bytes) else "\n"
        pre, sep, post = x.rpartition(nl)
        if sep:
            blank = type(nl)()
            tqdm.write(blank.join(self._buf + [pre, sep]),
                       end=blank, file=self._wrapped, nolock=nolock)
            self._buf[:] = [post]
            self.wrapper_setattr("_pending_lines", False)
        else:
            if self._buf and isinstance(self._buf[0], bytes) != isinstance(x, bytes):
                raise TypeError("cannot mix text and binary fragments")
            self._buf.append(x)

    def writelines(self, lines):
        """Redirect items without adding separators. Flush this wrapper for a final fragment."""
        stream = self._wrapped
        if getattr(stream, 'closed', False):
            raise ValueError("I/O operation on closed file.")
        for line in lines:
            if not isinstance(line, (str, bytes)):
                with memoryview(line) as view:
                    if not view.c_contiguous:
                        raise BufferError("expected a C-contiguous buffer")
                    line = view.tobytes()
            # Let the stream reject invalid fragments before we buffer them.
            if (b"\n" if isinstance(line, bytes) else "\n") not in line:
                stream.write(line[:0])
            self.write(line)
            if line and self._buf[-1]:
                self.wrapper_setattr("_pending_lines", True)

    def _drain_lines(self, force=False):
        # Keep ordinary write() fragments buffered until newline or destruction.
        if self._buf and (force or self._pending_lines):
            blank = self._buf[0][:0]
            pending = blank.join(self._buf)
            if pending:
                tqdm.write(pending, end=blank, file=self._wrapped)
            self._buf.clear()
            self.wrapper_setattr("_pending_lines", False)

    def flush(self):
        self._drain_lines()
        return self._wrapped.flush()

    def close(self):
        self._drain_lines()
        return self._wrapped.close()

    def __del__(self):
        try:
            self._drain_lines(force=True)
        except (OSError, ValueError):
            pass


def builtin_iterable(func):
    """Returns `func`"""
    warn("This function has no effect, and will be removed in tqdm==5.0.0",
         TqdmDeprecationWarning, stacklevel=2)
    return func


def tenumerate(iterable, start=0, total=None, tqdm_class=tqdm_auto, **tqdm_kwargs):
    """
    Equivalent of `numpy.ndenumerate` or builtin `enumerate`.

    Parameters
    ----------
    tqdm_class  : [default: tqdm.auto.tqdm].
    """
    try:
        import numpy as np
    except ImportError:
        pass
    else:
        if isinstance(iterable, np.ndarray):
            return tqdm_class(np.ndenumerate(iterable), total=total or iterable.size,
                              **tqdm_kwargs)
    return enumerate(tqdm_class(iterable, total=total, **tqdm_kwargs), start)


def tzip(iter1, *iter2plus, tqdm_class=tqdm_auto, **tqdm_kwargs):
    """
    Equivalent of builtin `zip`.

    Parameters
    ----------
    tqdm_class  : [default: tqdm.auto.tqdm].
    """
    yield from zip(tqdm_class(iter1, **tqdm_kwargs), *iter2plus)


def tmap(function, *sequences, **tqdm_kwargs):
    """
    Equivalent of builtin `map`.

    Parameters
    ----------
    tqdm_class  : [default: tqdm.auto.tqdm].
    """
    for i in tzip(*sequences, **tqdm_kwargs):
        yield function(*i)
