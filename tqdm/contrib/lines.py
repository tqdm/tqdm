"""Newline-delimited progress for log files and non-interactive consoles."""
from ..std import tqdm as std_tqdm

__all__ = ['tqdm', 'trange']


class tqdm(std_tqdm):
    """Write progress on separate lines instead of redrawing a terminal.

    Use `mininterval` or `miniters` to control the output frequency.
    Printed lines cannot be erased; `leave=False` skips the final refresh.
    Consecutive identical progress lines are written only once.
    """

    def __init__(self, *args, **kwargs):
        """Initialize the standard progress counter without a live display."""
        kwargs['gui'] = True  # Don't create the in-place status printer.
        self._last_line = self._last_n = None
        super().__init__(*args, **kwargs)
        if not self.disable and self.delay <= 0:
            self.refresh(lock_args=self.lock_args)

    def display(self, msg=None, pos=None):
        if self.delay > 0 and self._time() < self.start_t + self.delay:
            return False
        if msg is None:
            # tqdm.write() need not redraw an unchanged bar.
            msg = str(self)
            self._last_n = self.n
            if msg == self._last_line:
                return False
            self._last_line = msg
        self.fp.write(msg + '\n')
        getattr(self.fp, 'flush', lambda: None)()
        return True

    def clear(self, nolock=False):
        """There is no live line to erase."""

    def close(self):
        if getattr(self, 'disable', True):
            return
        super().close()
        leave = self.pos == 0 if self.leave is None else self.leave
        # A later elapsed time alone doesn't warrant another final line.
        if leave and self.n != self._last_n and self.last_print_t >= self.start_t + self.delay:
            with self._lock:
                self.display()


def trange(*args, **kwargs):
    """Shortcut for `tqdm.contrib.lines.tqdm(range(*args), **kwargs)`."""
    return tqdm(range(*args), **kwargs)
