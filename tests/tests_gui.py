from pytest import importorskip, mark, warns

from tqdm import TqdmExperimentalWarning


def test_gui_import():
    importorskip('tqdm.gui')


@mark.parametrize('iterable,total,xlabel', [
    (lambda: (i for i in range(2)), 5, 'percent'),
    (lambda: (i for i in range(2)), None, 'seconds'),
    (lambda: iter([0, 1]), None, 'seconds'),
    (lambda: [0, 1], None, 'percent'),
])
def test_gui_plot_mode(iterable, total, xlabel, monkeypatch):
    monkeypatch.setenv('MPLBACKEND', 'Agg')
    importorskip('matplotlib.pyplot')
    from tqdm.gui import tqdm

    with warns(TqdmExperimentalWarning), tqdm(iterable(), total=total, leave=False) as bar:
        assert bar.ax.get_xlabel() == xlabel
        assert list(bar) == [0, 1]
