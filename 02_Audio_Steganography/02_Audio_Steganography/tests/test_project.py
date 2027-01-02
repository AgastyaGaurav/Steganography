"""Black-box checks for PCM audio steganography. Run from this project folder."""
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
        correct = self.invoke("--answer", '104', practice=True)
        self.assertTrue(correct.endswith("Correct\n"))
        incorrect = self.invoke("--answer", "incorrect-response", practice=True, fail=True)
        self.assertIn("Try again", incorrect)

    def test_saved_carrier_and_capacity(self):
        carrier = ROOT / "test_data/silence.wav"
        original = ROOT / "assets/sample.txt"
        with tempfile.TemporaryDirectory() as directory:
            for mode in (0,):
                with self.subTest(mode=mode):
                    extra = [str(mode)] if mode else []
                    password = os.urandom(18).hex()
                    result = Path(directory) / f"encoded-{mode}{carrier.suffix}"
                    restored = Path(directory) / f"plain-{mode}.txt"
                    self.invoke("hide", carrier, original, result, *extra, phrase=password)
                    if mode == 3:
                        self.invoke("read", result, restored, phrase="incorrect demo phrase", fail=True)
                        self.assertFalse(restored.exists())
                    self.invoke("read", result, restored, phrase=password)
                    self.assertEqual(original.read_bytes(), restored.read_bytes())
                    self.invoke("read", result, restored, phrase=password, fail=True)
            oversized = Path(directory) / "oversized.txt"
            oversized.write_bytes(b"X" * 100000)
            missing = Path(directory) / "unused.bin"
            self.invoke("hide", carrier, oversized, missing, *[], fail=True)
            self.assertFalse(missing.exists())


if __name__ == "__main__":
    unittest.main()
