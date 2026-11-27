import os
import unittest

from _util import TmpRepo, run

WEAPON = ("id,name,grade,bullet_type,atk_damage,atk_speed,atk_boss,skill_id,art_key,description,_source\n"
          "0,Pea Shooter,0,single,10,1.0,,,wpn_pea,,PROPOSED: test\n"
          "1,Twin Shooter,1,single,22,1.0,,,wpn_twin,,PROPOSED: test\n")


class DataTools(TmpRepo):
    def setUp(self):
        super().setUp()
        run("studio_state.py", "init", "demo", "--repo", self.repo)
        self.d = os.path.join(self.repo, "design", "demo")

    def tool(self, script, *a, check=True):
        return run(script, *a, cwd=self.repo, check=check)

    def test_validate_flags_missing_column(self):
        self.write("design/demo/data/Weapon.csv", "id,name\n0,x\n")
        r = self.tool("validate.py", "--table", "Weapon", check=False)
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("ERROR", r.stdout + r.stderr)

    def test_export_and_import_roundtrip(self):
        self.write("design/demo/data/Weapon.csv", WEAPON)
        r = self.tool("export_xlsx.py")
        xlsx = [l.split()[-1] for l in r.stdout.splitlines() if l.startswith("ghi")]
        self.assertTrue(xlsx)
        path = os.path.join(self.d, xlsx[0])
        self.assertTrue(os.path.isfile(path))
        r = self.tool("import_xlsx.py", path)          # không --write: chỉ báo khác biệt
        self.assertEqual(r.returncode, 0)

    def test_originality_scan_clean(self):
        self.write("design/demo/steps/02_story/world.md", "# Thế giới\nMột hành tinh nguyên bản.\n")
        self.tool("originality_scan.py")

    def test_originality_scan_banned_term(self):
        pack = os.path.join(self.repo, "pack")
        self.write("pack/ref.yaml", "kind: idle_reference_pack\nformat: 1\nname: T\n"
                                    "originality: {banned_terms: [Zorblax]}\n")
        self.write("design/demo/steps/02_story/world.md", "Nhân vật Zorblax xuất hiện.\n")
        r = run("originality_scan.py", cwd=self.repo, env={"IDLE_REF": pack}, check=False)
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("Zorblax", r.stdout + r.stderr)


if __name__ == "__main__":
    unittest.main()
