import json
import os
import subprocess
import sys
import unittest

import yaml

from _util import ROOT, TmpRepo, run

STARTER = os.path.join(ROOT, "starter", "defense_shooter")


class RefPacks(TmpRepo):
    def test_starter_lookup(self):
        import ref
        self.assertEqual(ref.starter_root("defense_shooter"), STARTER)
        self.assertIsNone(ref.starter_root("resource_depletion"))

    def test_effective_manifest(self):
        import ref
        dep = {"name": "D", "genre": "resource_depletion", "_root": "/x"}
        e = ref.effective_manifest(dep, "defense_shooter")
        self.assertTrue(e["_starter"])
        self.assertEqual(e["_reference_only"], "D")
        self.assertIs(ref.effective_manifest(dep, "resource_depletion"), dep)
        self.assertTrue(ref.effective_manifest({}, "defense_shooter")["_starter"])
        self.assertEqual(ref.effective_manifest({}, "resource_depletion"), {})
        self.assertEqual(ref.pack_genres({}), ["defense_shooter"])

    def test_check_starter_ok(self):
        r = run("ref.py", "check", STARTER, "--json")
        out = json.loads(r.stdout)
        self.assertTrue(out["ok"], out)

    def test_check_broken_pack(self):
        self.write("bad/ref.yaml", "kind: idle_reference_pack\nformat: 1\nname: Bad\ngenre: tower_puzzle\n"
                                   "rules: missing.md\nmodel: {rules_ref: model/rr.py}\n"
                                   "tables: {weapon: w.csv}\n")
        self.write("bad/model/rr.py", "def new_state():\n    return {}\n")
        self.write("bad/w.csv", "id,dmg\n1,2\n")
        r = run("ref.py", "check", os.path.join(self.repo, "bad"), "--json", check=False)
        self.assertEqual(r.returncode, 1)
        errs = {x["what"] for x in json.loads(r.stdout)["rows"] if x["level"] == "ERR"}
        self.assertTrue({"genre", "rules", "tables.weapon"} <= errs, errs)

    def test_check_contract_missing(self):
        self.write("p/ref.yaml", "kind: idle_reference_pack\nformat: 1\nname: P\ngenre: defense_shooter\n"
                                 "model: {rules_ref: rr.py}\n")
        self.write("p/rr.py", "def new_state():\n    return {}\n")
        r = run("ref.py", "check", os.path.join(self.repo, "p"), "--json", check=False)
        rows = json.loads(r.stdout)["rows"]
        self.assertTrue(any(x["what"] == "model.rules_ref" and "thiếu" in x["detail"] for x in rows))

    def test_starter_cases_pass(self):
        r = subprocess.run([sys.executable, os.path.join(STARTER, "rules_ref.py")], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertNotIn("FAIL", r.stdout)


class Simulator(TmpRepo):
    def sim(self, template, model, days=2, extra=None):
        cfg = yaml.safe_load(open(os.path.join(ROOT, "templates", "sim", template), encoding="utf-8"))
        cfg.update(extra or {})
        p = self.write("sim_config.yaml", yaml.safe_dump(cfg, allow_unicode=True))
        prof = self.write("profiles.yaml", yaml.safe_dump({"profiles": {
            "f2p_active": {"sessions_per_day": 4, "session_minutes": 30, "check_targets": True},
            "vip": {"sessions_per_day": 5, "session_minutes": 30, "hard_per_day": 1500, "rebirth_mult": 5}}}))
        out = os.path.join(self.repo, "out")
        r = run("sim_core.py", "--model", os.path.join(ROOT, "scripts", model), "--profiles", prof, "--config", p,
                "--days", days, "--out", out, "--jobs", "1", cwd=self.repo)
        return r, json.load(open(os.path.join(out, "summary.json"), encoding="utf-8"))

    def test_defense_without_ref_uses_starter(self):
        r, s = self.sim("sim_config.yaml", "default_model.py")
        self.assertIn("bộ khởi đầu", r.stderr)
        self.assertGreater(s["f2p_active"]["final"]["best_n"], 50)
        self.assertGreaterEqual(s["f2p_active"]["final"]["rebirths"], 1)
        self.assertEqual(s["gate"]["overflow_profiles"], [])

    def test_starter_meets_template_targets(self):
        """Bộ khởi đầu phải qua cổng mốc mặc định của templates/sim/sim_config.yaml (hồ sơ f2p_active)."""
        _, s = self.sim("sim_config.yaml", "default_model.py", days=3)
        self.assertEqual(s["gate"]["off_target"], [])
        self.assertEqual(s["gate"]["not_reached"], [])

    def test_depletion_without_ref(self):
        _, s = self.sim("sim_config_depletion.yaml", "depletion_model.py", days=3)
        self.assertGreater(s["f2p_active"]["final"]["best_n"], 20)
        self.assertEqual(s["gate"]["overflow_profiles"], [])
        self.assertEqual(s["gate"]["off_target"], [])
        self.assertEqual(s["gate"]["not_reached"], [])

    def test_squad_without_ref(self):
        _, s = self.sim("sim_config_squad.yaml", "squad_model.py", days=3)
        self.assertGreater(s["f2p_active"]["final"]["best_n"], 30)
        self.assertEqual(s["gate"]["off_target"], [])
        self.assertEqual(s["gate"]["not_reached"], [])

    def test_every_genre_has_model_and_config(self):
        import ref
        for gid, g in ref.genres()["genres"].items():
            for k in ("sim_model", "sim_config"):
                self.assertTrue(os.path.isfile(os.path.join(ROOT, g[k])), (gid, k))
            if g.get("notes"):
                self.assertTrue(os.path.isfile(os.path.join(ROOT, g["notes"])), gid)
            cfg = yaml.safe_load(open(os.path.join(ROOT, g["sim_config"]), encoding="utf-8"))
            self.assertEqual(cfg.get("genre"), gid)

    def test_parallel_equals_sequential(self):
        _, a = self.sim("sim_config.yaml", "default_model.py", days=1)
        cfg = os.path.join(self.repo, "sim_config.yaml")
        out2 = os.path.join(self.repo, "out2")
        run("sim_core.py", "--model", os.path.join(ROOT, "scripts", "default_model.py"), "--profiles",
            os.path.join(self.repo, "profiles.yaml"), "--config", cfg, "--days", 1, "--out", out2, "--jobs", 2,
            cwd=self.repo)
        b = json.load(open(os.path.join(out2, "summary.json"), encoding="utf-8"))
        self.assertEqual(a, b)


if __name__ == "__main__":
    unittest.main()
