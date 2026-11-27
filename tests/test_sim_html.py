"""Test sim_html.py: báo cáo HTML một file từ thư mục kết quả simulator."""
import csv
import json
import os
import re
import shutil
import unittest

from _util import TmpRepo, run

SAMPLE = os.environ.get("SIM_SAMPLE_OUT", "")


def make_out(d):
    """Thư mục kết quả nhỏ, cùng định dạng sim_core.py ghi ra (dùng khi không có mẫu thật)."""
    os.makedirs(d, exist_ok=True)
    cols = ["day", "session", "play_min", "best_n", "n", "rebirths", "units", "power_lv", "speed_lv", "money_lv",
            "draws", "merges", "top_grade", "hard", "rebirth_cur", "overflow"]
    summary = {}
    for k, name in enumerate(["f2p_active", "f2p_low", "vip"]):
        rows = [dict(zip(cols, [day, 1, day * 30.0 * (k + 1), 100 + day * 10 * (k + 1), 90 + day, day // 3, 1,
                                10, 10, 10, day, day, 3, 20, 1.5 * day, 0])) for day in range(1, 8)]
        with open(os.path.join(d, f"timeline_{name}.csv"), "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=cols); w.writeheader(); w.writerows(rows)
        summary[name] = {"final": rows[-1], "milestones": 2}
    summary["gate"] = {"pass": False, "off_target": [["f2p_active", "first_rebirth", 35.2]], "not_reached": [],
                       "stuck_points": 1, "overflow_profiles": []}
    with open(os.path.join(d, "summary.json"), "w", encoding="utf-8") as f:
        json.dump(summary, f)
    with open(os.path.join(d, "milestones.csv"), "w", newline="", encoding="utf-8") as f:
        f.write("profile,day,deviation_pct,milestone,play_min,session,target_min\n"
                "f2p_active,1,35.2,first_rebirth,121.7,4,90\nf2p_low,2,,first_rebirth,60,1,90\n"
                "vip,1,,first_rebirth,20,1,90\n")
    with open(os.path.join(d, "stuck_points.csv"), "w", newline="", encoding="utf-8") as f:
        f.write("profile,best_n,day,detail,kind,play_min\nvip,150,3,vị trí đứng yên,stall,95.5\n")


class SimHtml(TmpRepo):
    def setUp(self):
        super().setUp()
        self.out = os.path.join(self.repo, "out")
        if SAMPLE and os.path.isdir(SAMPLE):
            # chép mẫu thật, bỏ log_*.csv (lớn, báo cáo không đọc)
            shutil.copytree(SAMPLE, self.out, ignore=shutil.ignore_patterns("log_*.csv"))
        else:
            make_out(self.out)
        with open(os.path.join(self.out, "summary.json"), encoding="utf-8") as f:
            self.profiles = [k for k in json.load(f) if k != "gate"]

    def render(self, *extra):
        run("sim_html.py", self.out, *extra)
        path = os.path.join(self.repo, "sim_report.html")
        self.assertTrue(os.path.isfile(path))
        with open(path, encoding="utf-8") as f:
            return f.read()

    def test_report(self):
        page = self.render()
        for p in self.profiles:
            self.assertIn(p, page)
        self.assertIn("<svg", page)
        self.assertIn("prefers-color-scheme: dark".replace(": ", ":"), page)
        self.assertRegex(page, r"<title>[^<]{3,40}</title>")
        # không có tham chiếu tài nguyên ngoài
        self.assertFalse(re.search(r'(src|href)\s*=\s*["\']?\s*(https?:)?//', page, re.I))
        self.assertNotIn("http://", page)
        self.assertNotIn("https://", page)
        self.assertNotIn("@import", page)

    def test_output_and_title(self):
        dest = os.path.join(self.repo, "x", "r.html")
        os.makedirs(os.path.dirname(dest))
        run("sim_html.py", self.out, "--title", "Sim tuần 3", "-o", dest)
        with open(dest, encoding="utf-8") as f:
            self.assertIn("<title>Sim tuần 3</title>", f.read())

    def test_escapes_csv_text(self):
        evil = '<script>alert(1)</script>'
        with open(os.path.join(self.out, "stuck_points.csv"), "a", encoding="utf-8", newline="") as f:
            csv.writer(f).writerow(self._stuck_row(evil))
        with open(os.path.join(self.out, "milestones.csv"), "a", encoding="utf-8", newline="") as f:
            f.write(f"{self.profiles[0]},1,,{evil},5,1,\n")
        page = self.render()
        self.assertNotIn(evil, page)
        self.assertIn("&lt;script&gt;alert(1)&lt;/script&gt;", page)
        self.assertEqual(page.count("<script>"), 1)  # chỉ script nội tuyến của trang

    def _stuck_row(self, detail):
        with open(os.path.join(self.out, "stuck_points.csv"), encoding="utf-8") as f:
            head = next(csv.reader(f))
        vals = {"profile": self.profiles[0], "best_n": "1", "day": "1", "detail": detail, "kind": "stall",
                "play_min": "3"}
        return [vals.get(h, "") for h in head]


if __name__ == "__main__":
    unittest.main()
