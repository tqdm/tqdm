"""Regression tests for interpreter shutdown behavior."""

import os
import subprocess  # nosec B404
import sys
import textwrap
from importlib import import_module


def test_pytest_parametrize_shutdown(tmp_path):
    """A tqdm instance held by pytest parametrize must not crash interpreter exit (#1678)."""
    test_file = tmp_path / "test_tqdm_parametrize.py"
    test_file.write_text(
        textwrap.dedent("""\
        import pytest
        from tqdm import tqdm

        @pytest.mark.parametrize('progress', (None, tqdm(desc='hola')))
        def test_poc(progress):
            if progress is not None:
                progress.total = 100
                progress.n = 20
                progress.refresh()
            assert 1 == 1
    """),
        encoding="utf-8",
    )
    package_root = os.path.dirname(
        os.path.dirname(os.path.abspath(import_module("tqdm").__file__))
    )
    env = os.environ.copy()
    pythonpath = env.get("PYTHONPATH")
    env["PYTHONPATH"] = os.pathsep.join(filter(None, (package_root, pythonpath)))
    result = subprocess.run(  # nosec B603
        [
            sys.executable,
            "-m",
            "pytest",
            str(test_file),
            "-q",
            "-o",
            "addopts=",
            "-p",
            "no:cacheprovider",
        ],
        capture_output=True,
        text=True,
        env=env,
        timeout=30,
        check=False,
    )
    assert result.returncode == 0, (
        f"exit code {result.returncode}\n{result.stdout}\n{result.stderr}"
    )
