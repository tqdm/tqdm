from tqdm.notebook import tqdm as tqdm_notebook


def test_notebook_disabled_description():
    """Test that set_description works for disabled tqdm_notebook"""
    with tqdm_notebook(1, disable=True) as t:
        t.set_description("description")


def test_notebook_ncols_uses_character_units(monkeypatch):
    """Numeric ncols is measured in characters, while CSS widths are preserved."""

    # Keep this test independent of the optional ipywidgets dependency.
    class Layout:
        pass

    class Widget:
        def __init__(self, **kwargs):
            self.layout = Layout()
            self.value = None

    class Container(Widget):
        def __init__(self, children):
            super().__init__()
            self.children = children

    namespace = tqdm_notebook.status_printer.__globals__
    monkeypatch.setitem(namespace, "IProgress", Widget)
    monkeypatch.setitem(namespace, "HTML", Widget)
    monkeypatch.setitem(namespace, "TqdmHBox", Container)

    container = tqdm_notebook.status_printer(None, total=1, ncols=79)
    assert container.layout.width == "79ch"

    for ncols in ("79px", "100%"):
        container = tqdm_notebook.status_printer(None, total=1, ncols=ncols)
        assert container.layout.width == ncols
