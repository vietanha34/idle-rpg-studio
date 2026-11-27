import os
import subprocess
import sys
import time
import unittest

from _util import SCRIPTS, TmpRepo, run

HOLD = ("import sys,time;sys.path.insert(0,sys.argv[1]);import studio_state as s\n"
        "with s.locked(sys.argv[2]):\n    print('held',flush=True);time.sleep(float(sys.argv[3]))\n")


class Lock(TmpRepo):
    def setUp(self):
        super().setUp()
        run("studio_state.py", "init", "demo", "--repo", self.repo)
        self.d = os.path.join(self.repo, "design", "demo")

    def hold(self, seconds):
        p = subprocess.Popen([sys.executable, "-c", HOLD, SCRIPTS, self.d, str(seconds)], stdout=subprocess.PIPE, text=True)
        self.assertEqual(p.stdout.readline().strip(), "held")
        return p

    def test_timeout_reports_holder(self):
        p = self.hold(30)
        try:
            t = time.monotonic()
            r = run("studio_state.py", "mode", "parallel", cwd=self.repo, env={"IDLE_LOCK_TIMEOUT": "1"}, check=False)
            self.assertNotEqual(r.returncode, 0)
            self.assertIn(str(p.pid), r.stderr)
            self.assertLess(time.monotonic() - t, 10)
        finally:
            p.kill(); p.wait()

    def test_dead_holder_releases(self):
        p = self.hold(30)
        p.kill(); p.wait()
        run("studio_state.py", "mode", "parallel", cwd=self.repo, env={"IDLE_LOCK_TIMEOUT": "2"})

    def test_waits_for_short_holder(self):
        p = self.hold(1)
        try:
            run("studio_state.py", "mode", "sequential", cwd=self.repo, env={"IDLE_LOCK_TIMEOUT": "10"})
        finally:
            p.wait()


if __name__ == "__main__":
    unittest.main()
