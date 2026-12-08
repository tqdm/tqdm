import gc

from pytest import raises

from tqdm.notebook import tqdm as tqdm_notebook


def test_notebook_disabled_description():
    """Test that set_description works for disabled tqdm_notebook"""
    with tqdm_notebook(1, disable=True) as t:
        t.set_description("description")


def test_close_after_failed_init(capsys, monkeypatch):
    """`__del__` must stay quiet when `__init__` fails part-way (GH #1668)"""
    monkeypatch.setattr('tqdm.notebook.IProgress', None)
    with raises(ImportError):
        tqdm_notebook(range(3))
    gc.collect()
    _, err = capsys.readouterr()
    assert 'Exception ignored' not in err
    assert 'AttributeError' not in err
