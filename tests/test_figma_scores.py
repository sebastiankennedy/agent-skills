import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest


CHECK = [
    sys.executable, "-B", "-X", "utf8",
    str(Path(__file__).resolve().parents[1] / "evals/figma-prd-review/check.py"),
]


class FigmaScoreTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.candidate = subprocess.check_output(
            [*CHECK, "--fingerprint"], text=True, encoding="utf-8"
        ).strip()

    def scores(self):
        return [
            {"id": i, "mode": "with-skill", "candidate": self.candidate,
             "marks": [1] * 6, "note": "合成测试数据", "veto": False}
            for i in range(1, 11)
        ]

    def check(self, scores, baseline=None):
        with TemporaryDirectory() as directory:
            command = CHECK.copy()
            for name, rows in (("scores", scores), ("baseline", baseline)):
                if rows is not None:
                    path = Path(directory) / f"{name}.json"
                    path.write_text(json.dumps(rows), encoding="utf-8")
                    command.extend([f"--{name}", str(path)])
            return subprocess.run(command, capture_output=True, text=True, encoding="utf-8")

    def test_missing_or_invalid_veto(self):
        for name in ("scores", "baseline"):
            for field in ({}, {"veto": None}, {"veto": 0}, {"veto": 1}, {"veto": "false"}):
                with self.subTest(name=name, field=field):
                    inputs = {"scores": self.scores(), "baseline": self.scores()}
                    row = inputs[name][5]
                    del row["veto"]
                    row.update(field)
                    result = self.check(**inputs)
                    self.assertNotEqual(result.returncode, 0)
                    self.assertIn(f"{name}.json", result.stderr)
                    self.assertIn("fp-06", result.stderr)
                    self.assertIn("veto", result.stderr)

    def test_veto_overrides_perfect_marks(self):
        scores = self.scores()
        result = self.check(scores, self.scores())
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("60/60", result.stdout)

        scores[5].update(veto=True, note="虚报已写入")
        result = self.check(scores)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("fp-06", result.stderr)
        self.assertIn("否决", result.stderr)
