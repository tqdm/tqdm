import gc

from pytest import importorskip, raises


def test_tk_import():
    importorskip('tqdm.tk')


def test_tk_close_after_failed_init(capsys, monkeypatch):
    """`__del__` must stay quiet when `__init__` fails part-way (GH #1668)"""
    tkinter = importorskip('tkinter')

    def boom(*_, **__):
        raise tkinter.TclError("no display name and no $DISPLAY environment variable")

    monkeypatch.setattr(tkinter, 'Tk', boom)
    from tqdm.tk import tqdm_tk
    with raises(tkinter.TclError):
        tqdm_tk(range(3))
    gc.collect()
    _, err = capsys.readouterr()
    assert 'Exception ignored' not in err
    assert 'AttributeError' not in err
