"""Test `tqdm.rich`."""
import gc

from pytest import importorskip, mark, raises


@mark.filterwarnings("ignore:rich is experimental/alpha:tqdm.std.TqdmExperimentalWarning")
def test_rich_no_total(capsys):
    """Test `tqdm.rich` on an iterable without a length, e.g. a generator"""
    rich = importorskip('tqdm.rich')
    with rich.tqdm(i for i in range(5)) as pbar:
        for _ in pbar:
            pass
    out, err = capsys.readouterr()
    assert not err
    assert '5/?' in out


def test_rich_fraction_column_no_total():
    """Test `FractionColumn` renders a `?` placeholder when total is unknown"""
    rich = importorskip('tqdm.rich')

    class Task:
        completed = 5
        total = None

    assert rich.FractionColumn().render(Task()).plain == "5/? "

    class SizedTask:
        completed = 3
        total = 10

    assert rich.FractionColumn().render(SizedTask()).plain == "3/10 "


@mark.filterwarnings("ignore:rich is experimental/alpha:tqdm.std.TqdmExperimentalWarning")
def test_rich_close_after_failed_init(capsys, monkeypatch):
    """`__del__` must stay quiet when `__init__` fails part-way (GH #1668)"""
    rich = importorskip('tqdm.rich')

    class BoomProgress(rich.Progress):
        def __init__(self, *_, **__):
            raise RuntimeError("no progress for you")

    monkeypatch.setattr(rich, 'Progress', BoomProgress)
    with raises(RuntimeError):
        rich.tqdm(range(3))
    gc.collect()
    _, err = capsys.readouterr()
    assert 'Exception ignored' not in err
    assert 'AttributeError' not in err
