"""Test sim_diff.py: so sánh hai thư mục out, ảnh chụp trong thiết kế tạm, lệnh run."""
import csv
import json
import os
import shutil
import unittest

import yaml

from _util import ROOT, TmpRepo, run

import studio_state

SAMPLE = os.environ.get("IDLE_SIM_SAMPLE")   # thư mục out thật (tuỳ chọn) để chạy thêm test trên dữ liệu thật


def fake_out(dst, tweak=None, gate_pass=None, extra_stuck=0):
    """Tạo thư mục out giả: summary/milestones/stuck_points tối thiểu (2 hồ sơ)."""
    os.makedirs(dst, exist_ok=True)
    ms = [{"profile": p, "milestone": m, "play_min": v, "day": 1, "session": 1, "target_min": "", "deviation_pct": ""}
          for p in ("f2p_active", "vip") for m, v in (("stage_5", 2.0), ("stage_10", 8.0), ("first_rebirth", 80.0))]
    for r in ms:
        if tweak and (r["profile"], r["milestone"]) == tweak[0]:
            r["play_min"] = tweak[1]
    with open(os.path.join(dst, "milestones.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(ms[0])); w.writeheader(); w.writerows(ms)
    stuck = [{"profile": "vip", "kind": "stall", "play_min": 100, "day": 2, "best_n": 50, "detail": "x"}] * (2 + extra_stuck)
    with open(os.path.join(dst, "stuck_points.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(stuck[0])); w.writeheader(); w.writerows(stuck)
    summary = {p: {"final": {"day": 30, "play_min": 900, "best_n": 500, "rebirths": 40}, "milestones": 3}
               for p in ("f2p_active", "vip")}
    summary["gate"] = {"pass": True if gate_pass is None else gate_pass, "off_target": [], "not_reached": [],
                       "stuck_points": len(stuck), "overflow_profiles": []}
    with open(os.path.join(dst, "summary.json"), "w", encoding="utf-8") as f:
        json.dump(summary, f)
    return dst


class Compare(TmpRepo):
    def test_text_and_json(self):
        a = fake_out(os.path.join(self.repo, "a"))
        b = fake_out(os.path.join(self.repo, "b"), tweak=(("vip", "stage_10"), 10.0), gate_pass=False, extra_stuck=3)
        r = run("sim_diff.py", "compare", a, b)
        self.assertIn("| vip | stage_10 | 8 | 10 | +25% |", r.stdout)
        self.assertIn("ĐẠT → TRƯỢT", r.stdout)
        self.assertIn("**Điểm kẹt:** 2 → 5", r.stdout)
        self.assertNotIn("| f2p_active | stage_5 |", r.stdout)   # mốc không đổi bị ẩn khi không có --all
        self.assertIn("| f2p_active | stage_5 |", run("sim_diff.py", "compare", a, b, "--all").stdout)
        j = json.loads(run("sim_diff.py", "compare", a, b, "--json").stdout)
        moved = [m for m in j["milestones"] if m["moved"]]
        self.assertEqual([(m["profile"], m["milestone"], m["change_pct"]) for m in moved], [("vip", "stage_10", 25.0)])
        self.assertEqual((j["gate"]["before"], j["gate"]["after"]), (True, False))
        self.assertEqual(j["stuck"]["by_profile"]["vip"], [2, 5])
        self.assertIsNone(j["inputs"])
        # dưới ngưỡng thì không tính là lệch
        j = json.loads(run("sim_diff.py", "compare", a, b, "--json", "--threshold", "30").stdout)
        self.assertFalse(any(m["moved"] for m in j["milestones"]))

    def test_missing_milestone_is_moved(self):
        a = fake_out(os.path.join(self.repo, "a"))
        b = fake_out(os.path.join(self.repo, "b"))
        rows = list(csv.DictReader(open(os.path.join(b, "milestones.csv"), encoding="utf-8")))
        rows = [r for r in rows if not (r["profile"] == "vip" and r["milestone"] == "first_rebirth")]
        with open(os.path.join(b, "milestones.csv"), "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
        j = json.loads(run("sim_diff.py", "compare", a, b, "--json").stdout)
        m = next(m for m in j["milestones"] if m["milestone"] == "first_rebirth" and m["profile"] == "vip")
        self.assertEqual((m["before"], m["after"], m["moved"]), (80.0, None, True))


@unittest.skipUnless(SAMPLE and os.path.isfile(os.path.join(SAMPLE or "", "summary.json")), "không có IDLE_SIM_SAMPLE")
class RealSample(TmpRepo):
    def test_tweak_one_milestone(self):
        a, b = os.path.join(self.repo, "a"), os.path.join(self.repo, "b")
        for dst in (a, b):
            os.makedirs(dst)
            for fn in ("summary.json", "milestones.csv", "stuck_points.csv"):
                shutil.copy(os.path.join(SAMPLE, fn), dst)
        rows = list(csv.DictReader(open(os.path.join(b, "milestones.csv"), encoding="utf-8")))
        r0 = rows[-1]
        r0["play_min"] = str(round(float(r0["play_min"]) * 1.5, 2))
        with open(os.path.join(b, "milestones.csv"), "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
        j = json.loads(run("sim_diff.py", "compare", a, b, "--json").stdout)
        self.assertEqual([(m["profile"], m["milestone"]) for m in j["milestones"] if m["changed"]],
                         [(r0["profile"], r0["milestone"])])
        self.assertEqual(j["stuck"]["total"][0], j["stuck"]["total"][1])
        self.assertIn("50%", run("sim_diff.py", "compare", a, b).stdout)


class InDesign(TmpRepo):
    def setUp(self):
        super().setUp()
        run("studio_state.py", "init", "g", cwd=self.repo)
        self.d = os.path.join(self.repo, "design", "g")
        self.out = os.path.join(self.d, "steps", "10_sim", "out")
        self.write("design/g/data/Weapon.csv", "id,atk_damage,atk_speed\n1,10,1\n")
        self.write("design/g/steps/06_formulas/rules_ref.py", "# r\n")

    def test_snapshot_compare_and_not_stale(self):
        fake_out(self.out)
        self.write("design/g/steps/10_sim/sim_config.yaml", "seed: 1\n")
        run("studio_state.py", "done", "simulator", cwd=self.repo)
        run("sim_diff.py", "snapshot", "--name", "truoc", cwd=self.repo)
        snap = os.path.join(self.d, ".studio", "sim_snapshots", "truoc")
        self.assertTrue(os.path.isfile(os.path.join(snap, "meta.json")))
        meta = json.load(open(os.path.join(snap, "meta.json"), encoding="utf-8"))
        self.assertIn("data/Weapon.csv", meta["inputs"])
        self.assertIn("steps/10_sim/sim_config.yaml", meta["inputs"])
        # ảnh chụp không làm bước 10 lỗi thời
        st, steps = studio_state.load_state(self.d), studio_state.load_steps()
        self.assertNotEqual(studio_state.evaluate(self.d, st, steps)["simulator"][0], "stale")
        # đổi thiết kế + kết quả
        self.write("design/g/data/Weapon.csv", "id,atk_damage,atk_speed\n1,12,1\n")
        fake_out(self.out, tweak=(("f2p_active", "first_rebirth"), 60.0))
        run("sim_diff.py", "snapshot", "--name", "sau", cwd=self.repo)
        j = json.loads(run("sim_diff.py", "compare", "truoc", "sau", "--json", cwd=self.repo).stdout)
        self.assertEqual(j["inputs"]["changed"], ["data/Weapon.csv"])
        self.assertEqual([m["change_pct"] for m in j["milestones"] if m["moved"]], [-25.0])
        # mặc định: A = ảnh chụp mới nhất ("sau"), B = out hiện tại -> không mốc nào đổi
        j = json.loads(run("sim_diff.py", "compare", "--json", cwd=self.repo).stdout)
        self.assertEqual(j["before"], "sau")
        self.assertFalse(any(m["changed"] for m in j["milestones"]))
        self.assertEqual(j["inputs"]["changed"], [])
        r = run("sim_diff.py", "snapshot", "--name", "sau", cwd=self.repo, check=False)
        self.assertNotEqual(r.returncode, 0)

    def test_run(self):
        sim = os.path.join(self.d, "steps", "10_sim")
        for rel in ("steps/06_formulas/rules_ref.py", "data/Weapon.csv"):   # dùng bảng/luật của bộ khởi đầu
            os.remove(os.path.join(self.d, rel))
        shutil.copy(os.path.join(ROOT, "scripts", "default_model.py"), os.path.join(sim, "model.py"))
        shutil.copy(os.path.join(ROOT, "templates", "sim", "sim_config.yaml"), os.path.join(sim, "sim_config.yaml"))
        with open(os.path.join(sim, "profiles.yaml"), "w", encoding="utf-8") as f:
            yaml.safe_dump({"profiles": {"f2p_active": {"sessions_per_day": 4, "session_minutes": 30,
                                                        "check_targets": True}}}, f)
        r = run("sim_diff.py", "run", "--days", 1, "--jobs", 1, cwd=self.repo)
        self.assertIn("Chưa có kết quả trước", r.stdout)
        run("studio_state.py", "done", "simulator", cwd=self.repo)
        cfg = yaml.safe_load(open(os.path.join(sim, "sim_config.yaml"), encoding="utf-8"))
        cfg["window_scale"] = 0.7
        with open(os.path.join(sim, "sim_config.yaml"), "w", encoding="utf-8") as f:
            yaml.safe_dump(cfg, f, allow_unicode=True)
        r = run("sim_diff.py", "run", "--days", 1, "--jobs", 1, cwd=self.repo)
        self.assertIn("# So sánh sim:", r.stdout)
        self.assertIn("sửa: `steps/10_sim/sim_config.yaml`", r.stdout)
        self.assertIn("10 simulator", r.stdout)   # sim_config đổi -> bước 10 lỗi thời
        self.assertTrue(os.path.isfile(os.path.join(sim, "diff.md")))
        self.assertEqual(len(os.listdir(os.path.join(self.d, ".studio", "sim_snapshots"))), 1)


if __name__ == "__main__":
    unittest.main()
