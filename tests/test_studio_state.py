import glob
import json
import os
import unittest

import yaml

from _util import ROOT, TmpRepo, run

STEPS = yaml.safe_load(open(os.path.join(ROOT, "references", "pipeline.yaml"), encoding="utf-8"))["steps"]


def sample_file(pattern):
    """Một đường dẫn cụ thể khớp mẫu writes của pipeline."""
    return pattern.replace("**/", "").replace("*", "x") + ("" if "." in os.path.basename(pattern) else ".md")


class StudioState(TmpRepo):
    def init(self):
        run("studio_state.py", "init", "demo", "--repo", self.repo)
        self.d = os.path.join(self.repo, "design", "demo")

    def st(self, *a, check=True):
        return run("studio_state.py", *a, cwd=self.repo, check=check)

    def finish(self, s):
        for p in s["writes"][:1]:
            self.write(os.path.join("design", "demo", sample_file(p)), f"{s['skill']}\n")
        self.st("done", s["skill"])
        if s.get("approval"):
            self.st("approve", s["skill"])

    def test_init_layout(self):
        self.init()
        for sub in ("output/gdd", "output/excel", "output/handoff", "data", ".studio"):
            self.assertTrue(os.path.isdir(os.path.join(self.d, sub)), sub)
        self.assertTrue(os.path.isfile(os.path.join(self.d, ".studio", "state.json")))
        self.assertTrue(os.path.isfile(os.path.join(self.d, "README.md")))
        self.assertEqual(self.st("next").stdout.split(), ["01", "interview"])
        self.assertNotEqual(self.st("init", "demo", "--repo", ".", check=False).returncode, 0)  # không ghi đè

    def test_done_requires_output(self):
        self.init()
        r = self.st("done", "interview", check=False)
        self.assertNotEqual(r.returncode, 0)

    def test_full_pipeline_optional_handoff(self):
        self.init()
        for s in STEPS:
            if not s.get("optional"):
                self.finish(s)
        self.assertEqual(self.st("next").stdout.strip(), "done")
        out = self.st("status").stdout
        self.assertIn("harness-handoff", out)
        self.assertIn("optional", out)
        ready = json.loads(self.st("ready", "--json").stdout)
        self.assertTrue(ready.get("all_done"))
        self.st("skip", "harness-handoff")
        self.assertIn("skipped", self.st("status").stdout)
        self.assertNotEqual(self.st("skip", "formulas", check=False).returncode, 0)   # bước bắt buộc không bỏ được

    def test_stale_after_input_change(self):
        self.init()
        for s in STEPS[:3]:
            self.finish(s)
        self.write("design/demo/steps/01_vision/answers.yaml", "changed: true\n")
        out = self.st("status").stdout
        self.assertRegex(out, r"world-story\s+stale")
        self.assertIn("interview", self.st("next").stdout)

    def test_approval_blocks_ready(self):
        self.init()
        s = STEPS[0]
        self.write(os.path.join("design", "demo", sample_file(s["writes"][0])))
        self.st("done", s["skill"])
        self.assertIn("needs_approval", self.st("status").stdout)
        self.assertEqual(json.loads(self.st("ready", "--json").stdout)["ready"], [])

    def test_decision_drafts_merge(self):
        self.init()
        self.write("design/demo/.studio/decisions/interview.md",
                   "## PROPOSED\n| draw_cost | giá rút 100 | thử | - | interview |\n## D\n- D-1 chọn màn dọc\n")
        self.finish(STEPS[0])
        text = open(os.path.join(self.d, "decisions.md"), encoding="utf-8").read()
        self.assertIn("giá rút 100", text)
        self.assertIn("màn dọc", text)
        self.assertFalse(os.path.exists(os.path.join(self.d, ".studio", "decisions", "interview.md")))

    def test_mode(self):
        self.init()
        self.st("mode", "parallel")
        self.assertIn("parallel", self.st("mode").stdout)

    def test_migrate_old_layout(self):
        d = os.path.join(self.repo, "design", "old")
        self.write("design/.current", "old\n")
        self.write("design/old/state.json", json.dumps({"slug": "old", "steps": {}}))
        self.write("design/old/01_vision/answers.yaml", "a: 1\n")
        self.write("design/old/data/Weapon.csv", "id\n1\n")
        self.assertNotEqual(self.st("status", check=False).returncode, 0)    # bố cục cũ: nhắc migrate
        self.st("migrate")
        self.assertTrue(os.path.isfile(os.path.join(d, ".studio", "state.json")))
        self.assertTrue(os.path.isfile(os.path.join(d, "steps", "01_vision", "answers.yaml")))
        self.assertTrue(os.path.isfile(os.path.join(d, "data", "Weapon.csv")))
        self.assertFalse(glob.glob(os.path.join(d, "01_vision")))
        self.st("status")


if __name__ == "__main__":
    unittest.main()
