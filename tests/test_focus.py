"""Exercise the public CLI using only temporary source files."""

import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "focus.py"


class FocusTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.source = self.root / "示例 file.py"
        self.source.write_text("a\nrun()\nb\nrun()\nend\n", encoding="utf-8")

    def cli(self, *args, code=0):
        proc = subprocess.run(
            [sys.executable, SCRIPT, *args], capture_output=True, text=True, check=False
        )
        self.assertEqual(proc.returncode, code, proc.stderr)
        return proc.stdout, proc.stderr

    def test_nearby_hits_and_overlapping_ranges(self):
        full, _ = self.cli(self.source, "-q", "run()", "-C", "1", "-L", "3:4")
        self.assertEqual(full.splitlines()[1:], ["1 a", "2 run()", "3 b", "4 run()", "5 end"])
        selected, _ = self.cli(self.source, "-L", "4:10", "-L", "2:4")
        self.assertEqual(selected.splitlines()[1:], ["2 run()", "3 b", "4 run()", "5 end"])

    def test_queries_are_literals_and_case_sensitive(self):
        out, _ = self.cli(self.source, "-q", "RUN()", "-q", ".*")
        self.assertIn("命中 0 行", out)
        out, _ = self.cli(self.source, "-q", "end", "-q", "run", "-C", "0")
        self.assertEqual(out.splitlines()[1:], ["2 run()", "4 run()", "5 end"])

    def test_budget_is_shared_between_files(self):
        second = self.root / "other.py"
        second.write_text("z\n", encoding="utf-8")
        out, _ = self.cli(self.source, second, "-L", "1", "--limit", "4")
        self.assertIn("1 a\n", out)
        self.assertNotIn("1 z", out)
        self.assertIn("省略 1 行", out)

    def test_fingerprint_checks_path_and_contents(self):
        first, _ = self.cli(self.source, "--full")
        marker = re.search(r"([a-f0-9]{20}) 全文", first)[1]
        same, _ = self.cli(self.source, "--full", "--seen", marker)
        self.assertIn("未变", same)
        self.assertNotIn("run()", same)
        copy = self.root / "other.py"
        copy.write_bytes(self.source.read_bytes())
        other, _ = self.cli(copy, "--full", "--seen", marker)
        self.assertIn("run()", other)
        self.source.write_text("changed\n", encoding="utf-8")
        changed, _ = self.cli(self.source, "--full", "--seen", marker)
        self.assertIn("changed", changed)

    def test_bad_options(self):
        for options in [
            ("-L", "0"),
            ("-L", "5:2"),
            ("--full", "-q", "a"),
            ("-q", ""),
            ("-q", "a", "--seen", "x"),
        ]:
            with self.subTest(options=options):
                self.cli(self.source, *options, code=2)

    def test_unreadable_and_sensitive_files_are_skipped(self):
        env = self.root / ".env.local"
        env.write_text("sentinel", encoding="utf-8")
        binary = self.root / "binary"
        binary.write_bytes(b"sentinel\0")
        huge = self.root / "large.py"
        with huge.open("wb") as stream:
            stream.truncate(4 * 1024 * 1024 + 1)
        out, err = self.cli(env, binary, huge, self.source, "--full", code=1)
        self.assertEqual(err.count("读取失败"), 3)
        self.assertNotIn("sentinel", out + err)
        self.assertIn("run()", out)

    def test_symbolic_link(self):
        shortcut = self.root / "link.py"
        try:
            shortcut.symlink_to(self.source)
        except OSError:
            self.skipTest("symlinks unavailable")
        out, _ = self.cli(shortcut, "--full", code=1)
        self.assertEqual(out, "")


if __name__ == "__main__":
    unittest.main()
