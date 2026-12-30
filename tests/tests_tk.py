from unittest.mock import Mock

from pytest import fixture, importorskip, mark, raises


def test_tk_import():
    importorskip('tqdm.tk')


@fixture
def tk_window(monkeypatch):
    tk = importorskip('tqdm.tk')
    window = Mock()
    monkeypatch.setattr(tk.tkinter, 'Toplevel', Mock(return_value=window))
    monkeypatch.setattr(tk.tkinter, 'DoubleVar', Mock())
    monkeypatch.setattr(tk.tkinter, 'StringVar', Mock())
    monkeypatch.setattr(tk, 'ttk', Mock())
    return tk, window


@mark.filterwarnings("ignore:GUI is experimental/alpha:tqdm.std.TqdmExperimentalWarning")
@mark.parametrize("geometry", [None, "+50+60", "500x120+50+60"])
def test_tk_geometry(tk_window, geometry):
    tk, window = tk_window
    parent = Mock()
    kwargs = {} if geometry is None else {'geometry': geometry}
    with tk.tqdm(total=1, tk_parent=parent, **kwargs):
        if geometry is None:
            window.geometry.assert_not_called()
        else:
            window.geometry.assert_called_once_with(geometry)
        parent.geometry.assert_not_called()


def test_tk_invalid_geometry(tk_window):
    tk, window = tk_window
    window.geometry.side_effect = tk.tkinter.TclError('bad geometry')
    with raises(tk.tkinter.TclError):
        tk.tqdm(tk_parent=Mock(), geometry='bad')
    window.destroy.assert_called_once_with()
