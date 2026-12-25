from unittest.mock import Mock, call

from pytest import importorskip, mark

pytestmark = mark.slow


@mark.filterwarnings("ignore:.*:DeprecationWarning")
def test_keras(caperr):
    """Test tqdm.keras.TqdmCallback"""
    TqdmCallback = importorskip('tqdm.keras').TqdmCallback
    np = importorskip('numpy')
    try:
        import keras as K
    except ImportError:
        K = importorskip('tensorflow.keras')

    # 1D autoencoder
    dtype = np.float32
    model = K.models.Sequential([
        K.layers.InputLayer((1, 1), dtype=dtype), K.layers.Conv1D(1, 1)])
    model.compile("adam", "mse")
    x = np.random.rand(100, 1, 1).astype(dtype)
    batch_size = 10
    batches = len(x) / batch_size
    epochs = 5

    # just epoch (no batch) progress
    model.fit(
        x,
        x,
        epochs=epochs,
        batch_size=batch_size,
        verbose=False,
        callbacks=[
            TqdmCallback(
                epochs,
                desc="training",
                data_size=len(x),
                batch_size=batch_size,
                verbose=0)])
    res = caperr()
    assert "training: " in res
    assert f"{epochs}/{epochs}" in res
    assert f"{batches}/{batches}" not in res

    # full (epoch and batch) progress
    model.fit(
        x,
        x,
        epochs=epochs,
        batch_size=batch_size,
        verbose=False,
        callbacks=[
            TqdmCallback(
                epochs,
                desc="training",
                data_size=len(x),
                batch_size=batch_size,
                verbose=2)])
    res = caperr()
    assert "training: " in res
    assert f"{epochs}/{epochs}" in res
    assert f"{batches}/{batches}" in res

    # auto-detect epochs and batches
    model.fit(
        x,
        x,
        epochs=epochs,
        batch_size=batch_size,
        verbose=False,
        callbacks=[TqdmCallback(desc="training", verbose=2)])
    res = caperr()
    assert "training: " in res
    assert f"{epochs}/{epochs}" in res
    assert f"{batches}/{batches}" in res

    # continue training (start from epoch != 0)
    initial_epoch = 3
    model.fit(
        x,
        x,
        initial_epoch=initial_epoch,
        epochs=epochs,
        batch_size=batch_size,
        verbose=False,
        callbacks=[TqdmCallback(desc="training", verbose=0,
                                miniters=1, mininterval=0, maxinterval=0)])
    res = caperr()
    assert "training: " in res
    assert f"{initial_epoch - 1}/{initial_epoch - 1}" not in res
    assert f"{epochs}/{epochs}" in res


@mark.filterwarnings("ignore:.*:DeprecationWarning")
@mark.parametrize("verbose", [0, 1])
def test_keras_display(monkeypatch, tmp_file, verbose):
    """Test tqdm.keras.TqdmCallback.display() in notebook and console modes"""
    TqdmCallback = importorskip('tqdm.keras').TqdmCallback
    importorskip('ipywidgets')
    importorskip('IPython.display')
    notebook = importorskip('tqdm.notebook')
    std = importorskip('tqdm.std')

    display_mock = Mock()
    monkeypatch.setattr(notebook, '_display', display_mock)

    cb_console = TqdmCallback(epochs=2, verbose=verbose, tqdm_class=std.tqdm, file=tmp_file)
    try:
        cb_console.display()
    finally:
        cb_console.on_train_end()
    display_mock.assert_not_called()

    cb_disabled = TqdmCallback(
        epochs=2, verbose=verbose, tqdm_class=notebook.tqdm, disable=True)
    try:
        cb_disabled.display()
    finally:
        cb_disabled.on_train_end()
    display_mock.assert_not_called()

    cb_nb = TqdmCallback(
        epochs=2, verbose=verbose, tqdm_class=notebook.tqdm, display=False)
    try:
        cb_nb.display()
        expected = [call(cb_nb.epoch_bar.container)]
        if verbose == 1:
            expected.append(call(cb_nb.batch_bar.container))
        assert display_mock.call_args_list == expected
    finally:
        cb_nb.on_train_end()
