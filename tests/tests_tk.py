from unittest.mock import Mock

from pytest import importorskip, raises


def test_tk_import():
    importorskip('tqdm.tk')


def test_cancel_closes_on_callback_error():
    tqdm = importorskip('tqdm.tk').tqdm
    bar = tqdm(disable=True, cancel_callback=Mock(side_effect=RuntimeError("cancel failed")))
    bar.close = Mock()
    with raises(RuntimeError, match="cancel failed"):
        bar.cancel()
    bar.close.assert_called_once_with()
