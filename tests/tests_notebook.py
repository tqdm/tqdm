from pytest import importorskip, mark

from tqdm.notebook import tqdm as tqdm_notebook


def test_notebook_disabled_description():
    """Test that set_description works for disabled tqdm_notebook"""
    with tqdm_notebook(1, disable=True) as t:
        t.set_description("description")


@mark.parametrize("leave,position,visible", [
    (True, 1, True), (False, 0, False), (None, 0, True), (None, 1, False)])
def test_notebook_leave(leave, position, visible):
    """Test that `leave=None` keeps only the bar at position 0."""
    importorskip('ipywidgets')
    with tqdm_notebook(total=1, leave=leave, position=position, display=False) as t:
        t.update()
    assert (t.container.layout.visibility != 'hidden') is visible
