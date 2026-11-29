"""Scripted shell-session expect tests (host mocks)."""

from __future__ import annotations

import os
import sys
import tempfile
import unittest
from io import StringIO
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from host.harness import load_gpio_hw, load_shell  # noqa: E402


class ExpectTests(unittest.TestCase):
    def setUp(self):
        load_gpio_hw()
        self.shell = load_shell()
        self.state = {"ns": {}, "hold": None}
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self._old = os.getcwd()
        os.chdir(self.tmp.name)
        self.addCleanup(os.chdir, self._old)

    def expect(self, lines, inputs=None):
        buf = StringIO()
        inputs = list(inputs or [])

        def capture(*a, **k):
            buf.write(" ".join(map(str, a)) + k.get("end", "\n"))

        def fake_input(_prompt=""):
            if not inputs:
                raise EOFError
            return inputs.pop(0)

        with mock.patch("builtins.print", side_effect=capture):
            with mock.patch("builtins.input", side_effect=fake_input):
                for line in lines:
                    self.shell.handle_line(line, self.state)
        return buf.getvalue()

    def test_tree_cp_diff_snip(self):
        Path("a.py").write_text("x=1\n")
        out = self.expect(["tree . 1", "cp a.py b.py", "diff a.py b.py"])
        self.assertIn("a.py", out)
        self.assertIn("identical", out)
        out = self.expect(["snip"])
        self.assertIn("servo", out)

    def test_fav_recent_run_args(self):
        Path("t.py").write_text("print(argv)\n")
        out = self.expect(["fav add t.py", "fav", "run t.py --pin 21"])
        self.assertIn("t.py", out)
        self.assertIn("ok", out.lower())

    def test_care_demo_and_validate_keys(self):
        out = self.expect(["care"])
        self.assertIn("dim_ms", out)


if __name__ == "__main__":
    unittest.main()
