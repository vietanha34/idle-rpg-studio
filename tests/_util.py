"""Tiện ích chung cho test: chạy script của plugin trong thư mục tạm."""
import os
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPTS = os.path.join(ROOT, "scripts")
sys.path.insert(0, SCRIPTS)


def run(script, *args, cwd=None, env=None, check=True):
    e = dict(os.environ)
    e.pop("IDLE_REF", None)
    e.update(env or {})
    r = subprocess.run([sys.executable, os.path.join(SCRIPTS, script), *map(str, args)], cwd=cwd, env=e,
                       capture_output=True, text=True, timeout=600)
    if check and r.returncode:
        raise AssertionError(f"{script} {' '.join(map(str, args))} thoát {r.returncode}\n{r.stdout}\n{r.stderr}")
    return r


class TmpRepo(unittest.TestCase):
    """Mỗi test có một repo game tạm."""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.repo = self._tmp.name

    def tearDown(self):
        self._tmp.cleanup()

    def write(self, rel, text="x\n"):
        p = os.path.join(self.repo, rel)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "w", encoding="utf-8") as f:
            f.write(text)
        return p
