import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


class SkipTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        (self.root / "cases").mkdir()
        (self.root / "out").mkdir()
        self.solution = self.root / "solution.py"
        self.solution.write_text("print(input())\n", encoding="utf-8")
        for name in ("1", "2", "sample"):
            (self.root / "cases" / f"{name}.toml").write_text(
                f'[main]\nin = "{name}"\nout = "{name}"\n', encoding="utf-8"
            )

    def invoke(self, *args):
        return subprocess.run(
            [
                sys.executable,
                "-m",
                "jjm",
                "test",
                str(self.solution),
                "-d",
                str(self.root),
                *args,
            ],
            capture_output=True,
            text=True,
        )

    def test_skip_omits_execution_and_comparison(self):
        skipped = self.root / "out" / "2"
        skipped.write_text("previous", encoding="utf-8")
        result = self.invoke("--skip", "2", "sample.toml", "--skip", "2")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("1.toml", result.stdout)
        self.assertNotIn("2.toml", result.stdout)
        self.assertNotIn("sample.toml", result.stdout)
        self.assertEqual(skipped.read_text(), "previous")
        self.assertFalse((self.root / "out" / "sample").exists())

    def test_unknown_case_is_reported_before_running(self):
        result = self.invoke("--skip", "missing")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("Unknown test case", result.stderr)
        self.assertFalse(list((self.root / "out").iterdir()))

    def test_runs_every_case_by_default(self):
        result = self.invoke()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.count("AC"), 3)
