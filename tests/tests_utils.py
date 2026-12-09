from ast import literal_eval
from collections import defaultdict
from typing import Union  # py<3.10

from pytest import warns

from tqdm.utils import disp_len, disp_trim, envwrap

LINK_ST = "\x1b]8;;https://example.com\x1b\\docs\x1b]8;;\x1b\\"
LINK_BEL = "\x1b]8;;https://example.com\x07docs\x1b]8;;\x07"
LINK_ID = "\x1b]8;id=foo;https://example.com\x1b\\docs\x1b]8;;\x1b\\"
LINK_SEMI_URL = "\x1b]8;;https://example.com/?a;b\x1b\\docs\x1b]8;;\x1b\\"


def test_disp_len_osc8():
    # OSC 8 hyperlinks (ST- and BEL-terminated) count as zero-width
    assert disp_len(LINK_ST) == 4
    assert disp_len(LINK_BEL) == 4
    # link ids and semicolons in the URL do not change the visible width
    assert disp_len(LINK_ID) == 4
    assert disp_len(LINK_SEMI_URL) == 4
    # other OSC sequences are zero-width too
    assert disp_len("\x1b]0;window title\x07") == 0
    assert disp_len("\x1b]52;c;aGVsbG8=\x1b\\") == 0
    # plain text and CSI sequences are unaffected
    assert disp_len("plain") == 5
    assert disp_len("\x1b[31mred\x1b[0m") == 3


def test_disp_trim_osc8():
    # no trimming needed: the complete link is returned unchanged
    assert disp_trim(LINK_ST, 4) == LINK_ST
    assert disp_trim(LINK_BEL, 4) == LINK_BEL
    # trimming into the label keeps the link well-formed: opener,
    # remaining label and a closer, at the requested visible width
    assert disp_trim(LINK_ST, 2) == "\x1b]8;;https://example.com\x1b\\do\x1b]8;;\x1b\\"
    assert disp_trim(LINK_BEL, 2) == "\x1b]8;;https://example.com\x07do\x1b]8;;\x1b\\"
    assert disp_trim(LINK_ST, 0) == "\x1b]8;;https://example.com\x1b\\\x1b]8;;\x1b\\"
    for length in range(5):
        trimmed = disp_trim(LINK_ST, length)
        assert disp_len(trimmed) == length
        # never leave an open hyperlink behind
        assert trimmed.endswith("\x1b]8;;\x1b\\")
    # a coloured link keeps its colour reset, after the closed link
    assert disp_trim("\x1b[31m" + LINK_ST, 2) == (
        "\x1b[31m\x1b]8;;https://example.com\x1b\\do\x1b]8;;\x1b\\\x1b[0m")
    # a second link opened after the first was closed: trimming past
    # the second link's label drops that link entirely
    two_links = LINK_ST + " and " + LINK_ST
    assert disp_len(two_links) == 13
    assert disp_trim(two_links, 6) == LINK_ST + " a"
    assert disp_trim(two_links, 10) == LINK_ST + " and " + (
        "\x1b]8;;https://example.com\x1b\\d\x1b]8;;\x1b\\")
    # plain text and CSI sequences behave as before
    assert disp_trim("hello", 3) == "hel"
    assert disp_trim("\x1b[31mfoo", 2) == "\x1b[31mfo\x1b[0m"
    assert disp_trim("\x1b[31mfoo\x1b[0m", 10) == "\x1b[31mfoo\x1b[0m"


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


def test_envwrap_annotations(monkeypatch):
    monkeypatch.setenv('FUNC_number', "1.1")
    monkeypatch.setenv('FUNC_string', "1.1")

    @envwrap("func")
    def annotated(number: Union[int, float] = None, string: int = None):
        return number, string

    assert (1.1, "1.1") == annotated()
