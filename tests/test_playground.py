"""Test playground.py: trang HTML chơi thử một file, bảng tra tính sẵn bằng model thật."""
import json
import os
import re
import shutil
import subprocess
import unittest

from _util import ROOT, TmpRepo, run

GENRES = ("defense_shooter", "resource_depletion", "hero_squad")
IDS = ("btn-play", "btn-speed-1", "btn-speed-1000", "btn-jump", "chk-autobuy", "btn-draw", "btn-merge", "btn-rebirth",
       "btn-offline", "btn-reset", "btn-export", "inv-strip", "ch-best", "ch-wall", "ch-gap", "warn-list")


def embedded(html, id_):
    m = re.search(r'<script type="application/json" id="%s">(.*?)</script>' % id_, html, re.S)
    return json.loads(m.group(1)) if m else None


class Playground(TmpRepo):
    def gen(self, *args):
        out = os.path.join(self.repo, "pg.html")
        run("playground.py", *args, "-o", out, cwd=self.repo)
        with open(out, encoding="utf-8") as f:
            return f.read()

    def test_template_mode_each_genre(self):
        for g in GENRES:
            with self.subTest(genre=g):
                html = self.gen("--genre", g, "--positions", "150")
                data = embedded(html, "pg-data")
                self.assertEqual(data["genre"], g)
                self.assertIsNone(embedded(html, "pg-flow"))
                self.assertEqual(len(data["positions"]), 150)
                self.assertFalse(re.search(r'(src|href)\s*=\s*["\']?https?:', html), "không được tải tài nguyên ngoài")
                self.assertNotIn("@import", html)
                for i in IDS:
                    self.assertIn(f'id="{i}"', html, i)
                for feat in ("Upgrade", "Draw", "Merge", "Rebirth", "Offline", "AutoBuy"):
                    self.assertIn(f'data-feature="{feat}"', html)
                self.assertIn("window.PG", html)
                self.assertIn("prefers-color-scheme:dark", html)
                self.assertRegex(html, r"<title>[^<]{1,40}</title>")

    def test_flow_embedding(self):
        self.assertIsNone(embedded(self.gen("--genre", "defense_shooter"), "pg-flow"))
        fl = embedded(self.gen("--genre", "defense_shooter", "--flow", "template"), "pg-flow")
        self.assertEqual(fl["source"], "templates/onboarding")
        self.assertGreaterEqual(len(fl["steps"]), 8)
        self.assertIn("Draw", [r["feature"] for r in fl["rules"]])
        # thiết kế có kịch bản riêng + lời thoại: auto lấy từ $D
        self.write("design/.current", "g\n")
        self.write("design/g/steps/11_journey/OnboardingFlow.csv",
                   "id,type,enter_when,done_when,next,dialog_key,_source\nhi,dialog,,,,ftue.hi,P\n")
        self.write("design/g/steps/11_journey/UnlockRules.csv", "feature,condition,ui_before,_source\nDraw,\"reached(1, 3)\",hidden,P\n")
        self.write("design/g/steps/02_story/dialog.csv", "key,speaker,line,context\nftue.hi,guide,Xin chào,ftue\n")
        fl = embedded(self.gen(), "pg-flow")
        self.assertEqual(fl["steps"][0]["id"], "hi")
        self.assertEqual(fl["dialog"]["ftue.hi"]["line"], "Xin chào")
        self.assertIsNone(embedded(self.gen("--flow", "none"), "pg-flow"))

    def test_tables_monotonic(self):
        for g in GENRES:
            with self.subTest(genre=g):
                d = embedded(self.gen("--genre", g, "--positions", "200", "--levels", "200"), "pg-data")
                pos = d["positions"]
                by_stage = {}
                for p in pos:
                    by_stage.setdefault(p["stage"], []).append(p)
                for s, ps in by_stage.items():  # HP không giảm trong một stage (trừ boss của defense: level cuối)
                    hp = [p["hp"] for p in ps if not p["boss"]]
                    self.assertEqual(hp, sorted(hp), f"stage {s}")
                firsts = [ps[0]["hp"] for _, ps in sorted(by_stage.items()) if not ps[0]["boss"]]
                self.assertEqual(firsts, sorted(firsts))
                for u in d["upgrades"]:
                    c = u["cost"]
                    self.assertGreater(len(c), 5, u["id"])
                    self.assertTrue(all(b > a for a, b in zip(c, c[1:])), u["id"])
                    self.assertEqual(len(u["value"]), u["max_lv"] + 1)
                    self.assertTrue(all(b >= a for a, b in zip(u["value"], u["value"][1:])), u["id"])
                for t in d["rebirth"]["tracks"]:
                    self.assertTrue(all(b > a for a, b in zip(t["price"], t["price"][1:])), t["id"])
                g_ = d["rebirth"]["gain"]
                self.assertEqual(g_, sorted(g_))
                self.assertAlmostEqual(sum(o["pct"] for o in d["draw"]["odds"]), 100, delta=0.1)
                pw = [x["power"] for x in d["grades"]]
                self.assertEqual(pw, sorted(pw))

    def test_design_mode_default_output(self):
        d = os.path.join(self.repo, "design", "g1")
        os.makedirs(os.path.join(d, "steps", "10_sim"))
        self.write("design/.current", "g1\n")
        shutil.copy(os.path.join(ROOT, "templates", "sim", "sim_config_depletion.yaml"),
                    os.path.join(d, "steps", "10_sim", "sim_config.yaml"))
        r = run("playground.py", cwd=self.repo)
        out = os.path.join(d, "steps", "10_sim", "playground.html")
        self.assertEqual(r.stdout.strip(), out)
        data = embedded(open(out, encoding="utf-8").read(), "pg-data")
        self.assertEqual(data["genre"], "resource_depletion")
        self.assertEqual(data["design"], "g1")

    def test_trace_costs_matches_upgrade_price(self):
        """rules_ref không có upgrade_price: giá dò bằng buy_all_affordable phải khớp giá thật."""
        import importlib.util
        import playground
        spec = importlib.util.spec_from_file_location("rr", os.path.join(ROOT, "starter", "defense_shooter", "rules_ref.py"))
        rr = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(rr)
        costs = playground.trace_costs(rr, rr.new_state(), list(rr.UPGRADES), 12)
        for k, c in costs.items():
            for lv, v in enumerate(c[:10]):
                self.assertAlmostEqual(v / rr.upgrade_price(k, lv), 1, places=6)


@unittest.skipUnless(shutil.which("node") and os.environ.get("PG_BROWSER", "1") != "0", "cần node + playwright")
class PlaygroundBrowser(TmpRepo):
    JS = r"""
const { chromium } = require('playwright');
(async () => {
  const b = await chromium.launch(); const out = {};
  for (const f of process.argv.slice(2)) {
    const p = await b.newPage({ viewport: { width: 375, height: 800 } }); const errs = [], ext = [];
    p.on('pageerror', e => errs.push(String(e))); p.on('console', m => { if (m.type() === 'error') errs.push(m.text()); });
    p.on('request', r => { if (/^https?:/.test(r.url())) ext.push(r.url()); });
    await p.goto('file://' + f);
    await p.click('#chk-autobuy'); await p.click('#btn-speed-100'); await p.click('#btn-play');
    await p.waitForTimeout(3000);
    out[f] = await p.evaluate(() => ({ best: PG.state.best, sw: document.documentElement.scrollWidth,
      api: ['on','emit','lockFeature','unlockFeature','showDialog','pointAt'].every(k => typeof PG[k] === 'function') }));
    out[f].errs = errs; out[f].ext = ext; await p.close();
  }
  console.log(JSON.stringify(out)); await b.close();
})();
"""

    def test_runs_in_chromium(self):
        try:
            subprocess.run(["node", "-e", "require('playwright')"], check=True, capture_output=True, timeout=60)
        except (subprocess.CalledProcessError, subprocess.TimeoutExpired):
            self.skipTest("không có playwright")
        files = []
        for g in GENRES:
            f = os.path.join(self.repo, g + ".html")
            run("playground.py", "--genre", g, "--positions", "200", "-o", f, cwd=self.repo)
            files.append(f)
        js = self.write("pw.js", self.JS)
        r = subprocess.run(["node", js, *files], capture_output=True, text=True, timeout=180)
        if r.returncode and "Executable doesn't exist" in r.stderr:
            self.skipTest("chromium chưa cài")
        self.assertEqual(r.returncode, 0, r.stderr)
        res = json.loads(r.stdout.strip().splitlines()[-1])
        for f, v in res.items():
            self.assertEqual(v["errs"], [], f)
            self.assertEqual(v["ext"], [], f)
            self.assertGreater(v["best"], 0, f)
            self.assertLessEqual(v["sw"], 375, f)
            self.assertTrue(v["api"], f)

    ONB = r"""
const { chromium } = require('playwright');
(async () => {
  const b = await chromium.launch(); const p = await b.newPage({ viewport: { width: 1280, height: 900 } }); const errs = [];
  p.on('pageerror', e => errs.push(String(e))); p.on('console', m => { if (m.type() === 'error') errs.push(m.text()); });
  await p.goto('file://' + process.argv[2]);
  const first = await p.evaluate(() => ({ hidden: document.getElementById('upgrades').hidden, cur: PG.onboarding.state().cur }));
  for (let i = 0; i < 40; i++) {
    if (await p.evaluate(() => document.getElementById('pg-dialog').classList.contains('open'))) {
      const bs = await p.$$('#pg-dialog-btns button'); await bs[0].click();
    } else {
      const t = await p.evaluate(() => (document.querySelector('.pg-point') || {}).id);
      if (t) { try { await p.click('#' + t, { timeout: 500 }); } catch (e) {} }
    }
    if (i === 3) await p.evaluate(() => { document.getElementById('chk-autobuy').click(); PG.setSpeed(100); PG.play(); });
    await p.waitForTimeout(200);
  }
  const r = await p.evaluate(() => { const s = PG.onboarding.state(); return { done: Object.keys(s.done), unlocked: s.unlocked, choice: s.choice }; });
  console.log(JSON.stringify({ first: first, r: r, errs: errs })); await b.close();
})();
"""

    def test_onboarding_in_chromium(self):
        try:
            subprocess.run(["node", "-e", "require('playwright')"], check=True, capture_output=True, timeout=60)
        except (subprocess.CalledProcessError, subprocess.TimeoutExpired):
            self.skipTest("không có playwright")
        f = os.path.join(self.repo, "onb.html")
        run("playground.py", "--genre", "defense_shooter", "--flow", "template", "--positions", "200", "-o", f, cwd=self.repo)
        r = subprocess.run(["node", self.write("onb.js", self.ONB), f], capture_output=True, text=True, timeout=180)
        if r.returncode and "Executable doesn't exist" in r.stderr:
            self.skipTest("chromium chưa cài")
        self.assertEqual(r.returncode, 0, r.stderr)
        res = json.loads(r.stdout.strip().splitlines()[-1])
        self.assertEqual(res["errs"], [])
        self.assertTrue(res["first"]["hidden"])                # Upgrade bị ẩn trước khi xong lời chào
        self.assertIn("first_upgrade", res["r"]["done"])        # block được gỡ khi bấm đúng nút
        self.assertIn(list(res["r"]["choice"].values())[0], ("A", "B"))
        self.assertTrue(res["r"]["unlocked"].get("Draw"))


if __name__ == "__main__":
    unittest.main()
