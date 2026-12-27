from pytest import importorskip, mark

from tqdm.notebook import tqdm as tqdm_notebook


def test_notebook_disabled_description():
    """Test that set_description works for disabled tqdm_notebook"""
    with tqdm_notebook(1, disable=True) as t:
        t.set_description("description")


@mark.parametrize('display', [False, True])
def test_notebook_widget_colour_and_display(tmp_file, display):
    """Normal widgets retain colour and explicit display=False semantics."""
    importorskip('ipywidgets')
    with tqdm_notebook(total=2, file=tmp_file, display=display, colour='red') as t:
        assert t.displayed is display
        assert t.colour == 'red'
        t.colour = 'blue'
        assert t.container.children[-2].style.bar_color == 'blue'
        t.update()
        t.refresh()
        assert t.container.children[-2].value == 1
        t.update()
    assert t.container.children[-2].bar_style == 'success'
    t.container.close()


def test_notebook_delayed_display_and_reset(tmp_file):
    """Manual widget display during delay must survive reset and hide on close."""
    importorskip('ipywidgets')
    with tqdm_notebook(total=2, file=tmp_file, display=False, delay=1000000,
                       leave=False) as t:
        assert not t.displayed
        t.refresh()
        assert t.displayed
        t.reset(total=3)
        assert t.container.children[-2].max == 3
        assert t.container.children[-2].value == 0
        t.update(3)
        t.refresh()
        assert t.container.children[-2].value == 3
    assert t.container.layout.visibility == 'hidden'
    t.container.close()
