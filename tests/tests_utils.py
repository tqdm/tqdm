from ast import literal_eval
from collections import defaultdict
from io import StringIO
from typing import Optional

from pytest import raises, warns

from tqdm.utils import Comparable, envwrap


def test_envwrap_none_default(monkeypatch):
    monkeypatch.setenv('FUNC_total', 'null')

    @envwrap("func", types={'total': float})
    def func(total=None):
        return total

    assert None is func()


def test_envwrap_null(monkeypatch):
    monkeypatch.setenv('FUNC_leave', 'null')

    @envwrap("func", types={'leave': Optional[bool]})
    def func(leave=True):
        return leave

    assert None is func()


def test_envwrap_deprecated(monkeypatch):
    monkeypatch.setenv('FUNC_A', "42")
    monkeypatch.setenv('FUNC_TyPe_HiNt', "1337")
    monkeypatch.setenv('FUNC_Unused', "x")

    with warns(DeprecationWarning, match="Trailing underscore in `name` is automatic"):
        @envwrap("FUNC_")
        def func(a=1, b=2, type_hint: int = None):
            return a, b, type_hint

    assert (42, 2, 1337) == func()
    assert (99, 2, 1337) == func(a=99)


def test_envwrap(monkeypatch):
    monkeypatch.setenv('NAME_FUNC_A', "42")
    monkeypatch.setenv('NAME_TyPe_HiNt', "1337")
    monkeypatch.setenv('NAME_unused', "x")

    @envwrap("name", "func")
    def func(a=1, b=2, type_hint: int = None):
        return a, b, type_hint

    assert (42, 2, 1337) == func()
    assert (99, 2, 1337) == func(a=99)


def test_envwrap_positional_override(monkeypatch):
    monkeypatch.setenv('FUNC_VALUE', '2')
    monkeypatch.setenv('FUNC_LIMIT', '4')

    @envwrap('func')
    def func(prefix, /, value=1, *, limit=3):
        return prefix, value, limit

    assert func('prefix') == ('prefix', 2, 4)
    assert func('prefix', value=5) == ('prefix', 5, 4)
    assert func('prefix', 5) == ('prefix', 5, 4)
    assert func('prefix', 5, limit=6) == ('prefix', 5, 6)


def test_envwrap_method_positional_override(monkeypatch):
    monkeypatch.setenv('FUNC_VALUE', '2')

    class Example:
        @envwrap('func', is_method=True)
        def method(self, value=1):
            return value

    example = Example()
    assert example.method() == 2
    assert example.method(3) == 3
    assert Example.method(example, 3) == 3


def test_envwrap_types(monkeypatch):
    monkeypatch.setenv('FUNC_notype', "3.14159")

    @envwrap("func", types=defaultdict(lambda: literal_eval))
    def func(notype=None):
        return notype

    assert 3.14159 == func()

    monkeypatch.setenv('FUNC_number', "1")
    monkeypatch.setenv('FUNC_string', "1")

    @envwrap("func", types={'number': int})
    def nofallback(number=None, string=None):
        return number, string

    assert (1, "1") == nofallback()


def test_envwrap_required_parameters(monkeypatch):
    monkeypatch.setenv('FUNC_NUMBER', "3")
    monkeypatch.setenv('FUNC_LABEL', "batch")

    @envwrap("func", types={'number': int})
    def func(number, label):
        return number, label

    assert func() == (3, "batch")  # pylint: disable=no-value-for-parameter


def test_envwrap_annotations(monkeypatch):
    monkeypatch.setenv('FUNC_number', "1.1")
    monkeypatch.setenv('FUNC_string', "1.1")

    @envwrap("func")
    def annotated(number: int | float = None, string: int = None):
        return number, string

    assert (1.1, "1.1") == annotated()


def test_envwrap_bool(monkeypatch):
    monkeypatch.setenv('FUNC_default_true', "False")
    monkeypatch.setenv('FUNC_default_false', "1")
    monkeypatch.setenv('FUNC_annotated', "0")
    monkeypatch.setenv('FUNC_fallback', "yes")

    @envwrap("func", types={'fallback': bool})
    def func(default_true=True, default_false=False, annotated: bool = None, fallback=None):
        return default_true, default_false, annotated, fallback

    assert (False, True, False, True) == func()


class _Comparable(Comparable):
    def __init__(self, value):
        self._comparable = value


def test_comparable_ordering():
    a, b = _Comparable(1), _Comparable(2)
    assert a < b
    assert a <= b
    assert a != b
    assert b > a
    assert b >= a
    assert _Comparable(1) == a
    assert not _Comparable(1) != a


def test_comparable_with_unrelated_type():
    """Comparing with an unrelated type must not raise."""
    a = _Comparable(1)
    assert not a == 1
    assert a != 1
    assert not a == object()
    with raises(TypeError):
        a < 1
    with raises(TypeError):
        a >= object()


def test_tqdm_comparison_with_unrelated_type():
    from tqdm import tqdm
    with tqdm(total=1, file=StringIO(), disable=True) as bar:
        assert not bar == 1
        assert bar != 1
