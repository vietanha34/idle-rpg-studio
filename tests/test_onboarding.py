"""Kiểm onboarding_check.py: ngôn ngữ biểu thức, kiểm tĩnh, chạy lại sim với bộ khởi đầu."""
import json
import os
import unittest

from _util import ROOT, TmpRepo, run

import onboarding_check as oc

RULES = """feature,condition,ui_before,used_when,hint_text_key,unlock_notice_key,story_reason,_source
Upgrade,true,hidden,,,unlock.upgrade,,PROPOSED
Draw,"reached(1, 3)",locked_hint,,hint.draw,unlock.draw,,PROPOSED
Merge,draws >= 2,hidden,,,unlock.merge,,PROPOSED
Rebirth,reached(13),teaser,,hint.rebirth,unlock.rebirth,,PROPOSED
"""
CO = """feature,stage,level,chapter,reason,_source
Draw,1,3,,,PROPOSED
Rebirth,13,1,,,PROPOSED
"""
FLOW = """id,type,enter_when,done_when,next,target,choice_options,branches,sets,resume,skippable,max_min,dialog_key,analytics_event,_source
intro,dialog,,,up1,,,,,continue,false,,ftue.intro,onb_intro_done,PROPOSED
up1,block,,buy.Power >= 1,pick,btn-upgrade-Power,,,,restart_step,false,2,ftue.up1,onb_up1_done,PROPOSED
pick,choice,,,,,"A=Sức mạnh;B=Kinh tế",A>pa;B>pb,,continue,false,,ftue.pick,onb_pick_done,PROPOSED
pa,point,,buy.Power >= 3,gift,btn-upgrade-Power,,,,continue,true,,ftue.pa,onb_pa_done,PROPOSED
pb,point,,buy.Money >= 1,gift,btn-upgrade-Money,,,,continue,true,,ftue.pb,onb_pb_done,PROPOSED
gift,reward,feature.Draw,,draw1,,,,state.hard+=200;flag.gift=1,continue,false,,ftue.gift,onb_gift_done,PROPOSED
draw1,point,,draws >= 1,rb,btn-draw,,,,skip_to:rb,true,,ftue.draw,onb_draw_done,PROPOSED
rb,point,feature.Rebirth,rebirths >= 1,,btn-rebirth,,,,continue,true,,ftue.rb,onb_rb_done,PROPOSED
"""


class ExprTest(unittest.TestCase):
    def env(self, **kw):
        base = {k: 0 for k in oc.SCALARS}
        base.update(step=oc.NS({"a": True}, False), choice=oc.NS({"c": "A"}, ""), feature=oc.NS({}, False),
                    flag=oc.NS({}, 0), buy=oc.NS({"Power": 3}, 0), m=oc.NS({}, 0), ms=oc.NS({}, False),
                    reached=lambda s, l=1: (5, 2) >= (s, l))
        base.update(kw)
        return base

    def test_ops(self):
        e = oc.compile_expr("stage >= 2 AND NOT feature.Draw OR step.zz")
        self.assertTrue(e(self.env(stage=2)))
        self.assertFalse(e(self.env(stage=1)))
        self.assertIn(("step", "zz"), e.refs)
        self.assertTrue(oc.compile_expr("choice.c = 'A' and buy.Power >= 3")(self.env()))
        self.assertTrue(oc.compile_expr("reached(5, 2) AND NOT reached(6)")(self.env()))
        self.assertIsNone(oc.compile_expr("  "))

    def test_reject(self):
        for bad in ("__import__('os')", "foo > 1", "x.y", "stage >=", "step", "open('f')", "[1][0]"):
            with self.assertRaises(oc.ExprError, msg=bad):
                oc.compile_expr(bad)


class CheckTest(TmpRepo):
    def design(self, flow=FLOW, rules=RULES, co=CO):
        d = os.path.join(self.repo, "design", "g")
        self.write("design/.current", "g\n")
        self.write("design/g/steps/11_journey/UnlockRules.csv", rules)
        self.write("design/g/steps/11_journey/OnboardingFlow.csv", flow)
        self.write("design/g/data/ContentsOpen.csv", co)
        return d

    def result(self, d):
        return json.load(open(os.path.join(d, "steps", "11_journey", "onboarding_check.json"), encoding="utf-8"))

    def test_static_errors(self):
        flow = FLOW.replace("A>pa;B>pb", "A>pa;C>nope").replace("draw1,point,,draws >= 1,rb", "draw1,point,,draws >= 1 AND step.ghost,rb")
        flow += "orphan,dialog,,,,,,,,continue,false,,,,PROPOSED\n"
        d = self.design(flow=flow, co=CO + "Arena,30,1,,,PROPOSED\n")
        r = run("onboarding_check.py", "--no-sim", cwd=self.repo, check=False)
        self.assertEqual(r.returncode, 1, r.stdout)
        msgs = " | ".join(i["msg"] for i in self.result(d)["issues"])
        for frag in ("nhánh 'C'", "'nope' không tồn tại", "step.ghost", "không tới được", "thiếu luật"):
            self.assertIn(frag, msgs)

    def test_replay_starter(self):
        d = self.design()
        r = run("onboarding_check.py", "--days", "1", cwd=self.repo, check=False)
        res = self.result(d)
        self.assertEqual(len(res["runs"]), 2, r.stdout)          # hai nhánh A, B
        self.assertTrue(all(x["finished"] for x in res["runs"]), r.stdout)
        self.assertTrue(res["pass"], r.stdout)
        run0 = res["runs"][0]
        self.assertIn("Rebirth", run0["unlocked"])
        self.assertLess(run0["unlocked"]["Draw"]["min"], run0["unlocked"]["Rebirth"]["min"])
        md = open(os.path.join(d, "steps", "11_journey", "onboarding_check.md"), encoding="utf-8").read()
        self.assertIn("```mermaid", md)
        self.assertIn("pick -->|A", md)

    def test_stuck_and_early_use(self):
        # Draw mở muộn hơn model cho rút -> ERROR; bước chờ điều kiện không bao giờ đúng -> ERROR
        rules = RULES.replace('"reached(1, 3)"', "reached(40)")
        flow = FLOW.replace("rb,point,feature.Rebirth,rebirths >= 1", "rb,point,feature.Rebirth,rebirths >= 99")
        d = self.design(rules=rules, flow=flow)
        r = run("onboarding_check.py", "--days", "1", cwd=self.repo, check=False)
        self.assertEqual(r.returncode, 1)
        msgs = " | ".join(i["msg"] for i in self.result(d)["issues"])
        self.assertIn("trước khi luật mở", msgs)
        self.assertIn("kẹt sau 1 ngày", msgs)

    def test_template_example(self):
        """Mẫu trong templates/onboarding/ phải qua kiểm với bộ khởi đầu."""
        t = os.path.join(ROOT, "templates", "onboarding")
        if not os.path.isfile(os.path.join(t, "OnboardingFlow.csv")):
            self.skipTest("chưa có mẫu")
        d = self.design(flow=open(os.path.join(t, "OnboardingFlow.csv"), encoding="utf-8").read(),
                        rules=open(os.path.join(t, "UnlockRules.csv"), encoding="utf-8").read())
        r = run("onboarding_check.py", "--days", "2", cwd=self.repo, check=False)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)


if __name__ == "__main__":
    unittest.main()
