"""Black-box checks for Steganography versus encryption. Run from this project folder."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


class ProjectTests(unittest.TestCase):
    def invoke(self, *args, practice=False, fail=False, phrase=None):
        program = "practice.py" if practice else "main.py"
        env = os.environ.copy()
        if phrase is not None:
            env["TRAIL_PASSPHRASE"] = phrase
        result = subprocess.run(
            [sys.executable, program, *map(str, args)], cwd=ROOT, env=env,
            capture_output=True, timeout=90,
        )
        error = result.stderr.decode("utf-8", errors="replace")
        self.assertNotIn("Traceback", error)
        self.assertEqual(result.returncode, 1 if fail else 0, error)
        return result.stdout.decode("utf-8").replace("\r\n", "\n")

    def test_default_example(self):
        expected = (ROOT / "test_data/expected.txt").read_text(encoding="utf-8")
        self.assertEqual(self.invoke(), expected)

    def test_worked_example(self):
        expected = (ROOT / "test_data/practice_expected.txt").read_text(encoding="utf-8")
        self.assertEqual(self.invoke("--explain", practice=True), expected)

    def test_prediction(self):
        correct = self.invoke("--answer", '44', practice=True)
        self.assertTrue(correct.endswith("Correct\n"))
        incorrect = self.invoke("--answer", "incorrect-response", practice=True, fail=True)
        self.assertIn("Try again", incorrect)

    def test_small_note(self):
        output = self.invoke("assets/sample.txt")
        self.assertIn("sealed bytes 49", output)
        self.assertIn("LSB slots 72", output)


if __name__ == "__main__":
    unittest.main()
