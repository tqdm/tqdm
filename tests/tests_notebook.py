from tqdm.notebook import tqdm as tqdm_notebook


def test_notebook_disabled_description():
    """Test that set_description works for disabled tqdm_notebook"""
    with tqdm_notebook(1, disable=True) as t:
        t.set_description("description")


def test_notebook_css_width():
    from pytest import importorskip

    importorskip('ipywidgets')
    with tqdm_notebook(total=2, ncols='100%', display=False) as bar:
        assert bar.container.layout.width == '100%'
        assert '0/2' in repr(bar.container)
        bar.update()
        bar.refresh()
