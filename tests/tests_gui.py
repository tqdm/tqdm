import gc

from pytest import importorskip, mark, raises


def test_gui_import():
    importorskip('tqdm.gui')


@mark.filterwarnings("ignore:GUI is experimental/alpha:tqdm.std.TqdmExperimentalWarning")
def test_gui_close_after_failed_init(capsys, monkeypatch):
    """`__del__` must stay quiet when `__init__` fails part-way (GH #1668)"""
    plt = importorskip('matplotlib.pyplot')

    def boom(*_, **__):
        raise RuntimeError("no figure for you")

    monkeypatch.setattr(plt, 'subplots', boom)
    from tqdm.gui import tqdm_gui
    with raises(RuntimeError):
        tqdm_gui(range(3))
    gc.collect()
    _, err = capsys.readouterr()
    assert 'Exception ignored' not in err
    assert 'AttributeError' not in err
