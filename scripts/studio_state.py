#!/usr/bin/env python3
"""Quản lý thư mục thiết kế và state.json cho bộ skill `idle`.

  studio_state.py init <slug> [--repo .]          tạo design/<slug>/ từ templates, đặt làm game hiện tại
  studio_state.py status [--design D]             bảng trạng thái 17 bước, bước lỗi thời, bước kế tiếp
  studio_state.py next [--design D]               in id + skill của bước kế tiếp cần chạy
  studio_state.py done <skill> [--design D]       ghi hash đầu vào/đầu ra sau khi skill xong
  studio_state.py approve <skill> [--design D]    ghi người dùng đã duyệt (điểm duyệt)
  studio_state.py reset <skill> [--design D]      đánh dấu bước (và mọi bước sau phụ thuộc) cần chạy lại

Không có --design thì đọc design/.current trong thư mục hiện tại.
"""
import argparse
import datetime as dt
import fnmatch
import glob
import hashlib
import json
import os
import shutil
import sys

import yaml

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PIPELINE = os.path.join(ROOT, "references", "pipeline.yaml")
TEMPLATE = os.path.join(ROOT, "templates", "design")
SUBDIRS = ["01_vision", "02_story", "03_loop", "04_heroes", "05_arsenal", "06_formulas", "07_progression",
           "08_economy", "09_monetization", "data", "sim/out", "journey", "ops", "art", "review", "gdd",
           "exports", "handoff"]
IGNORE = {"state.json"}


def load_steps():
    with open(PIPELINE, encoding="utf-8") as f:
        return yaml.safe_load(f)["steps"]


def now():
    return dt.datetime.now().isoformat(timespec="seconds")


def resolve_design(arg):
    if arg:
        return os.path.abspath(arg)
    cur = os.path.join("design", ".current")
    if os.path.exists(cur):
        slug = open(cur, encoding="utf-8").read().strip()
        return os.path.abspath(os.path.join("design", slug))
    sys.exit("Không tìm thấy design/.current. Chạy `init <slug>` hoặc truyền --design.")


def files_for(d, patterns, exclude=()):
    out = set()
    for p in patterns:
        for f in glob.glob(os.path.join(d, p), recursive=True):
            if os.path.isfile(f):
                rel = os.path.relpath(f, d)
                if rel in IGNORE or rel.startswith(".") or any(fnmatch.fnmatch(rel, e) for e in exclude):
                    continue
                out.add(rel)
    return sorted(out)


def digest(d, rels):
    h = hashlib.sha256()
    for rel in rels:
        h.update(rel.encode())
        with open(os.path.join(d, rel), "rb") as f:
            h.update(hashlib.sha256(f.read()).digest())
    return h.hexdigest()[:16]


def load_state(d):
    p = os.path.join(d, "state.json")
    if not os.path.exists(p):
        sys.exit(f"Không có {p}. Chạy `init` trước.")
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def save_state(d, st):
    st["updated"] = now()
    with open(os.path.join(d, "state.json"), "w", encoding="utf-8") as f:
        json.dump(st, f, ensure_ascii=False, indent=2)


def step_by_skill(steps, skill):
    for s in steps:
        if s["skill"] == skill or s["id"] == skill:
            return s
    sys.exit(f"Không có skill '{skill}' trong pipeline.")


def evaluate(d, st, steps):
    """Trả về dict skill -> (status, note). status: todo | done | stale | needs_approval."""
    res = {}
    for s in steps:
        rec = st["steps"].get(s["skill"], {})
        if rec.get("status") != "done":
            res[s["skill"]] = ("todo", "")
            continue
        ins = files_for(d, s["reads"], exclude=s["writes"])
        if digest(d, ins) != rec.get("input_hash"):
            res[s["skill"]] = ("stale", "đầu vào đã đổi")
            continue
        outs = files_for(d, s["writes"])
        if digest(d, outs) != rec.get("output_hash"):
            res[s["skill"]] = ("stale", "đầu ra bị sửa tay sau khi xong; chạy lại `done` nếu chủ ý")
            continue
        if s.get("approval") and not rec.get("approved"):
            res[s["skill"]] = ("needs_approval", "chờ người dùng duyệt")
            continue
        res[s["skill"]] = ("done", rec.get("done_at", ""))
    return res


def cmd_init(a):
    d = os.path.abspath(os.path.join(a.repo, "design", a.slug))
    if os.path.exists(os.path.join(d, "state.json")):
        sys.exit(f"{d} đã có state.json, không ghi đè.")
    os.makedirs(d, exist_ok=True)
    for sub in SUBDIRS:
        os.makedirs(os.path.join(d, sub), exist_ok=True)
    for name in os.listdir(TEMPLATE):
        dst = os.path.join(d, name)
        if not os.path.exists(dst):
            shutil.copy(os.path.join(TEMPLATE, name), dst)
    st = {"slug": a.slug, "created": now(), "plugin_root": ROOT, "steps": {}}
    save_state(d, st)
    with open(os.path.join(a.repo, "design", ".current"), "w", encoding="utf-8") as f:
        f.write(a.slug + "\n")
    print(f"Đã tạo {d}")


def cmd_status(a):
    d = resolve_design(a.design)
    st, steps = load_state(d), load_steps()
    ev = evaluate(d, st, steps)
    icon = {"todo": "○", "done": "✓", "stale": "!", "needs_approval": "?"}
    print(f"Game: {st['slug']}  ({d})")
    for s in steps:
        status, note = ev[s["skill"]]
        print(f" {icon[status]} {s['id']} {s['stage']} {s['skill']:<16} {status:<15} {note}")
    nxt = next_step(ev, steps)
    print("Bước kế tiếp:", f"{nxt['id']} {nxt['skill']}" if nxt else "không còn, mọi bước đã xong")


def next_step(ev, steps):
    for s in steps:
        if ev[s["skill"]][0] != "done":
            return s
    return None


def cmd_next(a):
    d = resolve_design(a.design)
    st, steps = load_state(d), load_steps()
    nxt = next_step(evaluate(d, st, steps), steps)
    print(f"{nxt['id']} {nxt['skill']}" if nxt else "done")


def cmd_done(a):
    d = resolve_design(a.design)
    st, steps = load_state(d), load_steps()
    s = step_by_skill(steps, a.skill)
    outs = files_for(d, s["writes"])
    if not outs:
        sys.exit(f"Skill {s['skill']} chưa ghi file nào khớp {s['writes']}.")
    ins = files_for(d, s["reads"], exclude=s["writes"])
    prev = st["steps"].get(s["skill"], {})
    st["steps"][s["skill"]] = {
        "status": "done", "done_at": now(), "inputs": ins, "outputs": outs,
        "input_hash": digest(d, ins), "output_hash": digest(d, outs),
        "approved": prev.get("approved", False) and prev.get("output_hash") == digest(d, outs),
    }
    save_state(d, st)
    print(f"{s['id']} {s['skill']}: ghi {len(outs)} file đầu ra, {len(ins)} file đầu vào.")


def cmd_approve(a):
    d = resolve_design(a.design)
    st, steps = load_state(d), load_steps()
    s = step_by_skill(steps, a.skill)
    rec = st["steps"].get(s["skill"])
    if not rec or rec.get("status") != "done":
        sys.exit("Bước chưa xong, chưa duyệt được.")
    rec["approved"], rec["approved_at"] = True, now()
    save_state(d, st)
    print(f"{s['id']} {s['skill']}: đã ghi duyệt.")


def cmd_reset(a):
    d = resolve_design(a.design)
    st, steps = load_state(d), load_steps()
    s = step_by_skill(steps, a.skill)
    st["steps"].pop(s["skill"], None)
    save_state(d, st)
    print(f"{s['id']} {s['skill']}: đặt lại. Các bước sau sẽ hiện 'stale' khi đầu vào của chúng đổi.")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    i = sub.add_parser("init"); i.add_argument("slug"); i.add_argument("--repo", default=".")
    for name in ("status", "next"):
        x = sub.add_parser(name); x.add_argument("--design")
    for name in ("done", "approve", "reset"):
        x = sub.add_parser(name); x.add_argument("skill"); x.add_argument("--design")
    a = p.parse_args()
    {"init": cmd_init, "status": cmd_status, "next": cmd_next, "done": cmd_done,
     "approve": cmd_approve, "reset": cmd_reset}[a.cmd](a)


if __name__ == "__main__":
    main()
