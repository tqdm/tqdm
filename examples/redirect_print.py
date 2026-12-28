"""Keep a progress bar readable while a library prints and logs to the console."""
import logging
import sys
from contextlib import contextmanager, redirect_stderr, redirect_stdout

from tqdm import tqdm
from tqdm.contrib import DummyTqdmFile
from tqdm.contrib.logging import logging_redirect_tqdm


@contextmanager
def std_out_err_redirect_tqdm():
    """
    Redirect whole lines; finish each line before switching streams.

    Both print streams share one line buffer. Interleaving partial lines from
    stdout and stderr can join text from unrelated messages.
    """
    console = sys.stderr
    output = DummyTqdmFile(console)
    # Let logging find its console handler before replacing the standard streams.
    with logging_redirect_tqdm(), redirect_stdout(output), redirect_stderr(output):
        yield console


def some_fun():
    print("A message on stdout")
    print("A message on stderr", file=sys.stderr)
    logging.info("A message from logging")


if __name__ == '__main__':
    logging.basicConfig(level=logging.INFO)
    with std_out_err_redirect_tqdm() as console, tqdm(total=1, file=console) as bar:
        some_fun()
        bar.update()
    print("Done!")  # back on stdout
