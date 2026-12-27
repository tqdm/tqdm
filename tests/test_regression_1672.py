import re
from io import StringIO

from tqdm import tqdm

ANSI_UP = "\x1b[A"
CONTROL = re.compile(r"(\r|\n|\x1b\[A)")


def render_jupyter(text):
    """Render text like Jupyter output: CR/LF work, ANSI cursor-up is ignored."""
    lines = [""]
    row = 0
    for part in CONTROL.split(text):
        if not part:
            continue
        if part == "\r":
            lines[row] = ""
        elif part == "\n":
            if row == len(lines) - 1:
                lines.append("")
            row += 1
        elif part == ANSI_UP:
            continue
        else:
            lines[row] += part
    return [line.strip() for line in lines if line.strip()]


def assert_latest(lines, expected):
    for label, state in expected.items():
        matches = [line for line in lines if line.startswith(label + ":")]
        assert matches and matches[-1] == state, (
            f"latest visible state for {label!r} should be {state!r}, "
            f"got {matches!r} in {lines!r}")
    assert not any(
        ("All:" in line and "Sub:" in line) for line in lines
    ), lines


def test_position_bars_independent_without_ansi_cursor_movement(monkeypatch):
    # External commands launched from Jupyter inherit this marker, while the
    # captured output stream does not implement ANSI cursor-up navigation.
    monkeypatch.setenv("JPY_PARENT_PID", "1")
    stream = StringIO()
    kwargs = {
        "total": 2,
        "file": stream,
        "ncols": 80,
        "mininterval": 0,
        "maxinterval": 0,
        "miniters": 1,
        "bar_format": "{desc}:{percentage:.0f}%",
    }
    outer = tqdm(desc="All", position=0, **kwargs)
    inner = tqdm(desc="Sub", position=1, leave=False, **kwargs)
    try:
        assert_latest(render_jupyter(stream.getvalue()),
                      {"All": "All:0%", "Sub": "Sub:0%"})
        inner.update()
        assert_latest(render_jupyter(stream.getvalue()),
                      {"All": "All:0%", "Sub": "Sub:50%"})
        outer.update()
        assert_latest(render_jupyter(stream.getvalue()),
                      {"All": "All:50%", "Sub": "Sub:50%"})
    finally:
        outer.close()
        inner.close()
