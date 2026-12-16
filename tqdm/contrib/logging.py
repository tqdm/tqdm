"""
Helper functionality for interoperability with stdlib `logging`.
"""
import logging
import sys
from collections.abc import Iterator
from contextlib import contextmanager

from ..std import tqdm as std_tqdm


class _TqdmLoggingHandler(logging.StreamHandler):
    def __init__(self, tqdm_class: type[std_tqdm] = std_tqdm):
        super().__init__()
        self.tqdm_class = tqdm_class

    def emit(self, record):
        try:
            msg = self.format(record)
            self.tqdm_class.write(msg, file=self.stream)
            self.flush()
        except (KeyboardInterrupt, SystemExit):
            raise
        except:  # noqa pylint: disable=bare-except
            self.handleError(record)


def _is_console_logging_handler(handler):
    return (isinstance(handler, logging.StreamHandler)
            and handler.stream in {sys.stdout, sys.stderr})


def _get_first_found_console_logging_handler(handlers):
    for handler in handlers:
        if _is_console_logging_handler(handler):
            return handler


@contextmanager
def logging_redirect_tqdm(
    loggers: list[logging.Logger] | None = None,
    tqdm_class: type[std_tqdm] = std_tqdm,
) -> Iterator[None]:
    """
    Context manager redirecting console logging to `tqdm.write()`, leaving
    other logging handlers (e.g. log files) unaffected.

    Parameters
    ----------
    loggers  : list, optional
      Which handlers to redirect (default: [logging.root]).
    tqdm_class  : optional

    Example
    -------
    ```python
    import logging
    from tqdm import trange
    from tqdm.contrib.logging import logging_redirect_tqdm

    LOG = logging.getLogger(__name__)

    if __name__ == '__main__':
        logging.basicConfig(level=logging.INFO)
        with logging_redirect_tqdm():
            for i in trange(9):
                if i == 4:
                    LOG.info("console logging redirected to `tqdm.write()`")
        # logging restored
    ```
    """
    if loggers is None:
        loggers = [logging.root]
    original_handlers_list = [logger.handlers for logger in loggers]
    try:
        for logger in loggers:
            orig_handler = _get_first_found_console_logging_handler(logger.handlers)
            if orig_handler is not None:
                tqdm_handler = _TqdmLoggingHandler(tqdm_class)
                tqdm_handler.setFormatter(orig_handler.formatter)
                tqdm_handler.stream = orig_handler.stream
                for log_filter in orig_handler.filters:
                    tqdm_handler.addFilter(log_filter)
                logger.handlers = [
                    handler for handler in logger.handlers
                    if not _is_console_logging_handler(handler)] + [tqdm_handler]
        yield
    finally:
        for logger, original_handlers in zip(loggers, original_handlers_list):
            logger.handlers = original_handlers


@contextmanager
def tqdm_logging_redirect(
    *args,
    loggers: list[logging.Logger] | None = None,
    tqdm_class: type[std_tqdm] = std_tqdm,
    **tqdm_kwargs,
) -> Iterator[None]:
    """
    Convenience shortcut for:
    ```python
    with tqdm_class(*args, **tqdm_kwargs) as pbar:
        with logging_redirect_tqdm(loggers=loggers, tqdm_class=tqdm_class):
            yield pbar
    ```

    Parameters
    ----------
    tqdm_class  : optional, (default: tqdm.std.tqdm).
    loggers  : optional, list.
    **tqdm_kwargs  : passed to `tqdm_class`.
    """
    with tqdm_class(*args, **tqdm_kwargs) as pbar:
        with logging_redirect_tqdm(loggers=loggers, tqdm_class=tqdm_class):
            yield pbar


@contextmanager
def loguru_redirect_tqdm(
        logger=None,  # type: Optional[Type[logger]],
):
    # type: (...) -> Iterator[None]
    """
    Context manager redirecting console logging to `tqdm.write()`, leaving
    other logging handlers (e.g. log files) unaffected.

    Parameters
    ----------
    logger  : loguru.logger

    Example
    -------
    ```python
    from loguru import logger
    from tqdm import trange
    from tqdm.contrib.logging import loguru_redirect_tqdm

    if __name__ == '__main__':
        with loguru_redirect_tqdm():
            for i in trange(90):
                time.sleep(0.01)

                if i % 10 == 1:
                    logger.warning("console logging redirected to `tqdm.write()`")
        # logging restored
    ```
    """
    if logger is None:
        try:
            from loguru import logger as _logger
        except ImportError:
            raise ImportError("loguru is not installed")

        logger: Type[logger] = _logger

    original_handler_dictionary = logger._core.handlers.copy()
    original_min_level = logger._core.min_level

    std_handlers_dictionary = {}
    try:
        for _id, handler in original_handler_dictionary.items():
            try:
                if handler._sink._stream.name in ('<stderr>', '<stdout>'):
                    std_handlers_dictionary[_id] = handler
            except AttributeError:
                continue
        # set no std_handlers
        logger._core.handlers = {id_: handler for id_, handler in original_handler_dictionary.items() if
                                 id_ not in std_handlers_dictionary}.copy()
        logger.add(lambda msg: std_tqdm.write(msg, end=""), colorize=True)
        yield
    finally:
        logger._core.handlers = original_handler_dictionary
        logger._core.min_level = original_min_level
