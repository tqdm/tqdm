import gc

from pytest import importorskip, mark, raises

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


def test_discord_close_after_failed_init(capsys, monkeypatch):
    """`__del__` must stay quiet when `__init__` fails part-way (GH #1668)"""
    discord = importorskip('tqdm.contrib.discord')

    def boom(self, *_, **__):
        raise RuntimeError("offline")

    monkeypatch.setattr(discord.DiscordIO, '__init__', boom)
    with raises(RuntimeError):
        discord.tqdm(range(3), token='x', channel_id=1)
    gc.collect()
    _, err = capsys.readouterr()
    assert 'Exception ignored' not in err
    assert 'AttributeError' not in err


def test_telegram_close_after_failed_init(capsys, monkeypatch):
    """`__del__` must stay quiet when `__init__` fails part-way (GH #1668)"""
    telegram = importorskip('tqdm.contrib.telegram')

    def boom(self, *_, **__):
        raise RuntimeError("offline")

    monkeypatch.setattr(telegram.TelegramIO, '__init__', boom)
    with raises(RuntimeError):
        telegram.tqdm(range(3), token='x', chat_id=1)
    gc.collect()
    _, err = capsys.readouterr()
    assert 'Exception ignored' not in err
    assert 'AttributeError' not in err
