import sys
from subprocess import check_output  # nosec B404

from pytest import mark


def repr_getattr_tqdm(attr, **env):
    return check_output(  # nosec B603
        [sys.executable, '-c', f"from tqdm import tqdm; print(repr(tqdm().{attr}), end='')"],
        text=True, env=env)


@mark.slow
@mark.parametrize('value,expected', [
    ('None', True), ('', False), ('yes', True), ('0', False), ('1', True)])
def test_env_disable(value, expected):
    assert repr(expected) == repr_getattr_tqdm('disable', TQDM_DISABLE=value)


@mark.slow
@mark.parametrize('attr,value,expected', [
    ('ncols', '42', 42), ('total', '1e3', 1000.0), ('leave', 'off', False),
    ('colour', 'red', 'red')])
def test_env_types(attr, value, expected):
    assert repr(expected) == repr_getattr_tqdm(attr, **{f'TQDM_{attr}': value})
