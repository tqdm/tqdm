from tqdm.notebook import tqdm as tqdm_notebook


def test_notebook_disabled_description():
    """Test that set_description works for disabled tqdm_notebook"""
    with tqdm_notebook(1, disable=True) as t:
        t.set_description("description")


def test_notebook_cleanup_after_widget_error(monkeypatch):
    from pytest import raises

    def fail(*args, **kwargs):
        raise ImportError('widget unavailable')

    monkeypatch.setattr(tqdm_notebook, 'status_printer', fail)
    bar = tqdm_notebook.__new__(tqdm_notebook)
    with raises(ImportError, match='widget unavailable'):
        bar.__init__(total=1)
    bar.close()
