from pytest import importorskip, mark

from tqdm.notebook import tqdm as tqdm_notebook


def test_notebook_disabled_description():
    """Test that set_description works for disabled tqdm_notebook"""
    with tqdm_notebook(1, disable=True) as t:
        t.set_description("description")


@mark.parametrize("bar_format", [
    "{l_bar}{bar:10}{r_bar}",
    "{l_bar}{bar:-10b}{r_bar}",
    "{l_bar}{bar:20u}{r_bar}",
])
def test_notebook_bar_format_specs(bar_format):
    """Format specs on `{bar}` should use the widget, not inline text."""
    importorskip('ipywidgets')
    with tqdm_notebook(range(10), bar_format=bar_format, display=False, mininterval=0) as t:
        t.update(5)
        ltext, _, rtext = t.container.children
        assert '50%' in ltext.value
        assert '5/10' in rtext.value
        assert '\u2588' not in rtext.value
        assert '|' not in rtext.value
