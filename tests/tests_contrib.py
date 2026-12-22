import sys
from importlib import import_module
from unittest.mock import Mock

from pytest import importorskip, mark

from tqdm import tqdm
from tqdm.contrib import tenumerate, tmap, tzip


@mark.parametrize("tqdm_kwargs", [{}, {"tqdm_class": tqdm}])
def test_enumerate(tqdm_kwargs, caperr):
    a = range(9)
    assert list(tenumerate(a, **tqdm_kwargs)) == list(enumerate(a))
    assert list(tenumerate(a, 42, **tqdm_kwargs)) == list(enumerate(a, 42))
    caperr()

    _ = list(tenumerate(iter(a), **tqdm_kwargs))
    assert "100%" not in caperr()
    _ = list(tenumerate(iter(a), total=len(a), **tqdm_kwargs))
    assert "100%" in caperr()


def test_enumerate_numpy(caperr):
    np = importorskip("numpy")
    a = np.random.random((42, 7))
    assert list(tenumerate(a)) == list(np.ndenumerate(a))
    assert "100%" in caperr()


@mark.parametrize("tqdm_kwargs", [{}, {"tqdm_class": tqdm}])
def test_zip(tqdm_kwargs):
    a = range(9)
    b = [i + 1 for i in a]
    gen = tzip(a, b, **tqdm_kwargs)
    assert gen != list(zip(a, b))
    assert list(gen) == list(zip(a, b))


@mark.parametrize("tqdm_kwargs", [{}, {"tqdm_class": tqdm}])
def test_map(tqdm_kwargs):
    a = range(9)
    b = [i + 1 for i in a]
    gen = tmap(lambda x: x + 1, a, **tqdm_kwargs)
    assert gen != b
    assert list(gen) == b


@mark.parametrize('name,bot_io', [
    ('telegram', 'TelegramIO'), ('discord', 'DiscordIO'), ('slack', 'SlackIO')])
def test_bot_leave_false(name, bot_io, monkeypatch, tmp_file):
    """A cleared bar returns the cursor to the start of the line"""
    if name == 'slack':
        monkeypatch.setitem(sys.modules, 'slack_sdk', Mock())
    else:
        importorskip('requests')
    module = import_module(f'tqdm.contrib.{name}')
    monkeypatch.setattr(module, bot_io, Mock())
    for _ in module.tqdm(range(3), file=tmp_file, leave=False):
        pass
    assert tmp_file.getvalue().endswith('\r')
