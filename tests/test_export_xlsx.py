import os
import unittest

from openpyxl import load_workbook

from _util import TmpRepo, run

GRADE = ("grade,letter,damage_mult,merge_count,frame_color,_source\n"
         "0,C,1.0,3,grey,PROPOSED: test\n"
         "1,B,1.25,3,green,PROPOSED: test\n")
WEAPON = ("id,name,grade,bullet_type,atk_damage,atk_speed,atk_boss,skill_id,art_key,description,_source\n"
          "0,Pea Shooter,0,single,10,1.5,,,wpn_pea,,PROPOSED: test\n"
          "1,Twin Shooter,1,single,22,1.0,,,wpn_twin,,ref: test\n")
GACHA = ("pool,currency,price,rates,guarantee,pity,_source\n"
         "basic,gem,100,0:90;1:10,,,PROPOSED: test\n"
         "premium,gem,300,0:60;1:40,,,PROPOSED: test\n")
DEFINE = ("key,value,_source\n"
          "base_hp,100,PROPOSED: test\n"
          "growth,1.15,PROPOSED: test\n"
          "boss hp,5000000000,PROPOSED: test\n")


class ExportXlsx(TmpRepo):
    def setUp(self):
        super().setUp()
        run("studio_state.py", "init", "demo", "--repo", self.repo)
        self.d = os.path.join(self.repo, "design", "demo")
        self.write("design/demo/data/Grade.csv", GRADE)
        self.write("design/demo/data/Weapon.csv", WEAPON)
        self.write("design/demo/data/Gacha.csv", GACHA)

    def export(self, *a):
        r = run("export_xlsx.py", *a, cwd=self.repo)
        return {os.path.basename(l.split()[-1]): os.path.join(self.d, l.split()[-1])
                for l in r.stdout.splitlines() if l.startswith("ghi")}

    def test_formatting(self):
        wb = load_workbook(self.export()["Arsenal.xlsx"])
        ws = wb["Weapon"]
        self.assertEqual(ws.auto_filter.ref, "A1:K3")
        self.assertEqual(ws.freeze_panes, "A2")
        head = [c.value for c in ws[1]]
        speed = ws.cell(2, head.index("atk_speed") + 1)
        self.assertTrue(speed.number_format.startswith("0.00"))
        self.assertEqual(ws.cell(2, head.index("id") + 1).number_format, "0")
        dv = [d for d in ws.data_validations.dataValidation if d.type == "list"]
        self.assertTrue(any("Grade" in d.formula1 for d in dv))
        readme = wb["_README"]
        links = [c.hyperlink.location or c.hyperlink.target for r in readme.iter_rows() for c in r if c.hyperlink]
        self.assertTrue(any("Weapon" in l for l in links))
        self.assertNotIn("_Curves", wb.sheetnames)       # không có Define.csv thì không có _Curves

    def test_rates_total_formula(self):
        wb = load_workbook(self.export()["Arsenal.xlsx"])
        ws = wb["_Rates"]
        last = [c.value for c in ws[ws.max_row - 2]]
        self.assertTrue(last[0].startswith("Σ"))
        self.assertEqual(last[1], "=SUM(B2:B3)")
        self.assertEqual(last[2], "=SUM(C2:C3)")
        self.assertTrue(ws.cell(ws.max_row - 2, 2).font.i)

    def test_define_names(self):
        self.write("design/demo/data/Define.csv", DEFINE)
        books = self.export("--all-in-one")
        for b in ("Arsenal.xlsx", "Formulas.xlsx", "GameData.xlsx"):
            wb = load_workbook(books[b])
            self.assertIn("_Curves", wb.sheetnames)
            names = set(wb.defined_names)
            self.assertTrue({"base_hp", "growth", "boss_hp"} <= names, (b, names))
            self.assertIn("_Curves", wb.defined_names["growth"].attr_text)
        ws = load_workbook(books["Formulas.xlsx"])["_Curves"]
        self.assertTrue(str(ws["B2"].value).replace("'", "").startswith("=Define!"))   # liên kết sống tới sheet Define

    def test_roundtrip_no_diff(self):
        self.write("design/demo/data/Define.csv", DEFINE)
        books = self.export("--all-in-one")
        for path in books.values():
            r = run("import_xlsx.py", path, cwd=self.repo)
            self.assertIn("Tổng 0 khác biệt", r.stdout, (path, r.stdout))


if __name__ == "__main__":
    unittest.main()
