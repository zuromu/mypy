"""Regression tests for incremental cache freshness."""

from __future__ import annotations

import os
import shutil
import tempfile
import unittest

from mypy import api


class TestIncrementalCacheMtime(unittest.TestCase):
    def setUp(self) -> None:
        self.tempdir = tempfile.mkdtemp()
        self.oldcwd = os.getcwd()
        os.chdir(self.tempdir)
        os.mkdir("src")
        self.write("src/__init__.py", "")
        self.write("src/app.py", "from src.lib import f\ny: int = f(1)\n")

    def tearDown(self) -> None:
        os.chdir(self.oldcwd)
        shutil.rmtree(self.tempdir)

    def write(self, path: str, content: str) -> None:
        with open(path, "w", encoding="utf8") as file:
            file.write(content)

    def run_mypy(self) -> tuple[str, str, int]:
        return api.run(["--cache-dir", ".mypy_cache", "src"])

    def test_equal_size_edit_within_the_same_second_is_not_cached(self) -> None:
        self.write("src/lib.py", "def f(x: int) -> int: return x\n")
        stdout, stderr, status = self.run_mypy()
        self.assertEqual(status, 0, stdout + stderr)

        before = os.stat("src/lib.py")
        self.write("src/lib.py", "def f(x: str) -> str: return x\n")
        self.assertEqual(os.stat("src/lib.py").st_size, before.st_size)
        # Same integer second, later nanosecond, as a rapid edit leaves it.
        os.utime("src/lib.py", ns=(before.st_atime_ns, before.st_mtime_ns + 1))

        stdout, stderr, status = self.run_mypy()
        self.assertIn("incompatible type", stdout, stdout + stderr)
        self.assertEqual(status, 1, stdout + stderr)
