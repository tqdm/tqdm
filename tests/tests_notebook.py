from pytest import importorskip, mark

from tqdm.notebook import tqdm as tqdm_notebook


def test_notebook_disabled_description():
    """Test that set_description works for disabled tqdm_notebook"""
    with tqdm_notebook(1, disable=True) as t:
        t.set_description("description")


@mark.parametrize('bar_format', ['{bar}{postfix}', '{postfix}'])
def test_notebook_clear_postfix(bar_format):
    importorskip('ipywidgets')
    with tqdm_notebook(total=1, bar_format=bar_format, display=False) as t:
        right = t.container.children[2]
        t.set_postfix_str('retrying')
        assert 'retrying' in right.value
        t.set_postfix_str()
        assert right.value == ''
