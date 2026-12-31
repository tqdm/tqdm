import os
import sys
from subprocess import check_output  # nosec B404

from pytest import mark

from tqdm import tqdm


def env_update(env):
    return {**{k: v for k, v in os.environ.items() if not k.startswith('TQDM_')}, **env}


def repr_getattr_tqdm(attr, **env):
    return check_output(  # nosec B603
        [sys.executable, '-c', f"from tqdm import tqdm; print(repr(tqdm().{attr}), end='')"],
        text=True, env=env_update(env))


def test_env_read_at_call_time(monkeypatch):
    """`TQDM_*` set after importing tqdm must still be honoured."""
    # The overrides used to be collected when `envwrap` ran, i.e. at import, so
    # a script could not disable tqdm for a library it calls later on.
    progress = tqdm(total=1)
    assert progress.leave is True
    progress.close()

    monkeypatch.setenv('TQDM_LEAVE', 'off')
    progress = tqdm(total=1)
    assert progress.leave is False
    progress.close()

    monkeypatch.setenv('TQDM_NCOLS', '42')
    progress = tqdm(total=1)
    assert progress.ncols == 42
    progress.close()


@mark.slow
@mark.parametrize('value,expected', [
    ('None', True), ('null', True), ('', False), ('yes', True), ('no', False),
    ('off', False), ('0', False), ('1', True), ('garbage', 'garbage')])
def test_env_disable(value, expected):
    assert repr(expected) == repr_getattr_tqdm('disable', TQDM_DISABLE=value)


@mark.slow
@mark.parametrize('attr,value,expected', [
    ('ncols', '42', 42), ('total', '1e3', 1000.0), ('leave', 'off', False),
    ('colour', 'red', 'red')])
def test_env_types(attr, value, expected):
    assert repr(expected) == repr_getattr_tqdm(attr, **{f'TQDM_{attr}': value})
