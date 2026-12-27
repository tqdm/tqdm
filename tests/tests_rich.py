"""Test `tqdm.rich`."""
from io import StringIO

from pytest import importorskip, mark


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


@mark.filterwarnings("ignore:rich is experimental/alpha:tqdm.std.TqdmExperimentalWarning")
@mark.parametrize('total,expected', [(5, '7.5/12.5'), (None, '7.5/?')])
def test_rich_numeric_unit_scale(total, expected):
    rich = importorskip('tqdm.rich')
    Console = importorskip('rich.console').Console
    output = StringIO()
    console = Console(file=output, width=100, color_system=None)
    now = 0

    with rich.tqdm(total=total, unit='items', unit_scale=2.5, mininterval=0,
                   options={'console': console, 'auto_refresh': False,
                            'get_time': lambda: now}) as pbar:
        now = 1
        pbar.update()
        now = 2
        pbar.update(2)

    assert expected in output.getvalue()
    assert '5.00 items/s' in output.getvalue()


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
