import os
import sys
from subprocess import check_output  # nosec B404

from pytest import mark


def env_update(env):
    return {**{k: v for k, v in os.environ.items() if not k.startswith('TQDM_')}, **env}


def repr_getattr_tqdm(attr, **env):
    return check_output(  # nosec B603
        [sys.executable, '-c', f"from tqdm import tqdm; print(repr(tqdm().{attr}), end='')"],
        text=True, env=env_update(env))


@mark.slow
@mark.parametrize('value,expected', [
    ('None', True), ('null', True), ('', False), ('yes', True), ('no', False),
    ('off', False), ('0', False), ('1', True), ('garbage', 'garbage')])
def test_env_disable(value, expected):
    assert repr(expected) == repr_getattr_tqdm('disable', TQDM_DISABLE=value)


@mark.slow
@mark.parametrize('attr,value,expected', [
    ('ncols', '42', 42), ('total', '1e3', 1000.0), ('leave', 'off', False),
    ('colour', 'red', 'red'), ('ascii', '1', True), ('ascii', 'True', True),
    ('unit_scale', '1000', 1000.0), ('initial', '0.5', 0.5),
    ('unit_divisor', '1024.0', 1024.0), ('leave', 'None', None)])
def test_env_types(attr, value, expected):
    assert repr(expected) == repr_getattr_tqdm(attr, **{f'TQDM_{attr}': value})


@mark.slow
def test_env_ascii_bar():
    code = ("import os; os.environ['TQDM_ASCII'] = '1'; "
            "from tqdm import tqdm; list(tqdm(range(3)))")
    check_output([sys.executable, '-c', code], text=True, env=env_update({}))
