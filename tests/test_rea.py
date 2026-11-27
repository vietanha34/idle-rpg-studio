"""REA: yêu cầu xuất bộ tham chiếu, khung templates/ref_pack khớp chuẩn, dò REA đã cài chưa."""
import json
import os
import shutil

from _util import ROOT, TmpRepo, run

TEMPLATE = os.path.join(ROOT, "templates", "ref_pack")
STARTER = os.path.join(ROOT, "starter", "defense_shooter")


class Rea(TmpRepo):
    def test_request_stdout_filled(self):
        r = run("ref.py", "rea-request", "--game", "Game X", "--genre", "defense_shooter", "--apk", "/apk/x.apk",
                "--out", "/packs/x", cwd=self.repo)
        out = r.stdout
        self.assertIn("Game X", out)
        self.assertIn("/apk/x.apk", out)
        self.assertIn("/packs/x", out)
        self.assertIn("`defense_shooter`", out)
        self.assertIn(os.path.join(ROOT, "scripts", "ref.py") + " check /packs/x", out)
        self.assertNotRegex(out, r"\{(game|apk_path|genre|out_dir|plugin|rea_\w+|sim_model)\}")
        self.assertIn("Cài REA", r.stderr)

    def test_request_written_to_design(self):
        self.write("design/.current", "demo\n")
        os.makedirs(os.path.join(self.repo, "design", "demo"), exist_ok=True)
        r = run("ref.py", "rea-request", "--game", "Game Y", "--genre", "resource_depletion", cwd=self.repo)
        p = os.path.join(self.repo, "design", "demo", ".studio", "rea_request.md")
        self.assertEqual(os.path.realpath(r.stdout.strip()), os.path.realpath(p))
        text = open(p, encoding="utf-8").read()
        self.assertIn("Game Y", text)
        self.assertIn("idle-ref-packs/game-y", text)
        self.assertIn("depletion_model.py", text)

    def test_request_bad_genre(self):
        r = run("ref.py", "rea-request", "--game", "G", "--genre", "nope", cwd=self.repo, check=False)
        self.assertNotEqual(r.returncode, 0)

    def test_template_matches_spec(self):
        """Khung điền bằng số của bộ khởi đầu phải qua `ref.py check --sim` không ERR."""
        pack = os.path.join(self.repo, "pack")
        shutil.copytree(TEMPLATE, pack)
        shutil.copy(os.path.join(STARTER, "rules_ref.py"), os.path.join(pack, "model", "rules_ref.py"))
        shutil.copy(os.path.join(STARTER, "cases.json"), os.path.join(pack, "model", "cases.json"))
        shutil.copy(os.path.join(STARTER, "weapon.csv"), os.path.join(pack, "tables", "weapon.csv"))
        shutil.copy(os.path.join(STARTER, "wave.csv"), os.path.join(pack, "tables", "wave.csv"))
        r = run("ref.py", "check", pack, "--genre", "defense_shooter", "--sim", "--json", cwd=self.repo, check=False)
        out = json.loads(r.stdout)
        self.assertTrue(out["ok"], out)
        self.assertTrue(any(x["what"] == "sim 1 ngày" and x["level"] == "OK" for x in out["rows"]), out)

    def test_empty_template_contract(self):
        """Khung trống đủ tên hàm/hằng của giao kèo (chưa chạy được sim)."""
        r = run("ref.py", "check", TEMPLATE, "--genre", "defense_shooter", "--json", cwd=self.repo, check=False)
        self.assertTrue(json.loads(r.stdout)["ok"], r.stdout)

    def test_status(self):
        home = os.path.join(self.repo, "home")
        os.makedirs(home)
        st = lambda: json.loads(run("ref.py", "rea-status", "--json", "--home", home).stdout)["status"]  # noqa: E731
        self.assertEqual(st(), "missing")
        self.write("home/.claude.json", "{not json")
        self.assertEqual(st(), "unknown")
        self.write("home/.claude.json", json.dumps({"projects": {"/x": {"mcpServers": {"rea": {}}}}}))
        self.assertEqual(st(), "installed")
        os.remove(os.path.join(home, ".claude.json"))
        os.makedirs(os.path.join(home, ".claude", "skills", "reverse-engineer-anything"))
        self.assertEqual(st(), "installed")
        r = run("ref.py", "rea-status")
        self.assertIn(r.stdout.strip(), ("installed", "missing", "unknown"))
