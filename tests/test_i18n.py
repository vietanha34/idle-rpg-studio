"""Bản tiếng Anh của bộ câu hỏi phỏng vấn phải cùng cấu trúc với bản tiếng Việt."""
import os
import tempfile
import unittest

import yaml

from _util import ROOT, run

BASE = os.path.join(ROOT, "references", "interview.yaml")
EN = os.path.join(ROOT, "references", "interview.en.yaml")


class I18n(unittest.TestCase):
    def test_en_matches_vi(self):
        r = run("check_i18n.py", BASE, EN, check=False)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("OK", r.stdout)

    def test_detects_mismatch(self):
        with open(EN, encoding="utf-8") as f:
            data = yaml.safe_load(f)
        q = data["rounds"][0]["questions"][0]
        q["options"].append("Extra option")
        q["follow_up"][0]["when"] = q["options"][0]
        with tempfile.TemporaryDirectory() as d:
            bad = os.path.join(d, "bad.yaml")
            with open(bad, "w", encoding="utf-8") as f:
                yaml.safe_dump(data, f, allow_unicode=True)
            r = run("check_i18n.py", BASE, bad, check=False)
        self.assertEqual(r.returncode, 1)
        self.assertIn("gameplay.genre", r.stdout)


if __name__ == "__main__":
    unittest.main()
