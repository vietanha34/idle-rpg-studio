#!/usr/bin/env python3
"""So sánh kết quả simulator trước/sau một thay đổi thiết kế (lệnh /idle:diff).

  sim_diff.py snapshot [--design D] [--name N] [--logs]   chụp $D/steps/10_sim/out vào kho ảnh chụp
  sim_diff.py compare [A] [B] [--design D] [--json] [--all] [--threshold 10]
                                                          so A với B (thư mục out hoặc tên ảnh chụp);
                                                          mặc định A = ảnh chụp mới nhất, B = out hiện tại
  sim_diff.py run [--design D] [--days 30] [--jobs N] [--json]
                                                          chụp out hiện tại làm "before", chạy lại sim như skill
                                                          simulator, so sánh, ghi $D/steps/10_sim/diff.md và in
                                                          các bước pipeline lỗi thời

Ảnh chụp nằm ở $D/.studio/sim_snapshots/<tên>/ (không phải steps/10_sim/): studio_state bỏ qua mọi đường dẫn
bắt đầu bằng "." nên ảnh chụp không làm bước 10 lỗi thời, và không lọt vào đầu vào `**/*` của bước 15/16.
Mặc định không chép log_*.csv (lớn, so sánh không dùng); thêm --logs để chép.
Mỗi ảnh chụp có meta.json: thời điểm, hash data/*.csv, steps/06_formulas/rules_ref.py, steps/10_sim/sim_config.yaml
(và model.py, profiles.yaml). `run` ghi .studio/sim_last_run.json để ảnh chụp "trước" mang hash của đầu vào đã sinh ra
out/ đó, không phải file đã sửa sau; out/ không do `run` sinh ra thì lấy hash file đang có (inputs_from: current).
"""
import argparse
import csv
import datetime as dt
import glob
import hashlib
import json
import os
import shutil
import subprocess
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import studio_state  # noqa: E402

SCRIPTS = os.path.dirname(os.path.abspath(__file__))
SIM = "steps/10_sim"
SNAP = os.path.join(studio_state.META, "sim_snapshots")
INPUTS = ["data/*.csv", "steps/06_formulas/rules_ref.py", SIM + "/sim_config.yaml",
          SIM + "/model.py", SIM + "/profiles.yaml"]


def now():
    return dt.datetime.now().isoformat(timespec="seconds")


def snap_root(d):
    return os.path.join(d, SNAP)


def input_hashes(d):
    """Hash từng file đầu vào của sim (đường dẫn tương đối với $D)."""
    out = {}
    for pat in INPUTS:
        for f in sorted(glob.glob(os.path.join(d, pat))):
            if os.path.isfile(f):
                with open(f, "rb") as fh:
                    out[os.path.relpath(f, d)] = hashlib.sha256(fh.read()).hexdigest()[:16]
    return out


LAST_RUN = os.path.join(studio_state.META, "sim_last_run.json")


def _sha(p):
    try:
        with open(p, "rb") as f:
            return hashlib.sha256(f.read()).hexdigest()[:16]
    except OSError:
        return None


def record_run(d):
    """Sau mỗi lần `run`: ghi hash đầu vào đã sinh ra out/ hiện tại (khớp theo hash summary.json)."""
    rec = {"time": now(), "summary": _sha(os.path.join(d, SIM, "out", "summary.json")), "inputs": input_hashes(d)}
    with open(os.path.join(d, LAST_RUN), "w", encoding="utf-8") as f:
        json.dump(rec, f, ensure_ascii=False, indent=2)


def out_inputs(d):
    """Hash đầu vào ứng với out/ hiện tại: lấy từ lần `run` gần nhất nếu out/ chưa bị thay,
    không thì hash các file đang có (có thể đã sửa sau lần chạy sim). Trả về (inputs, nguồn)."""
    rec = read_json(os.path.join(d, LAST_RUN)) or {}
    if rec.get("summary") and rec.get("summary") == _sha(os.path.join(d, SIM, "out", "summary.json")):
        return rec.get("inputs", {}), "run"
    return input_hashes(d), "current"


def snapshots(d):
    """Danh sách ảnh chụp, cũ trước mới sau (theo meta.ts, thiếu thì mtime thư mục)."""
    root = snap_root(d)
    if not os.path.isdir(root):
        return []
    rows = []
    for n in os.listdir(root):
        p = os.path.join(root, n)
        if not os.path.isfile(os.path.join(p, "summary.json")):
            continue
        meta = read_json(os.path.join(p, "meta.json")) or {}
        rows.append((meta.get("ts") or os.path.getmtime(p), n))
    return [n for _, n in sorted(rows)]


def read_json(p):
    try:
        with open(p, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return None


def take_snapshot(d, name=None, logs=False):
    src = os.path.join(d, SIM, "out")
    if not os.path.isfile(os.path.join(src, "summary.json")):
        sys.exit(f"{src} chưa có summary.json: chưa chạy sim, không có gì để chụp.")
    base = name or dt.datetime.now().strftime("%Y%m%d-%H%M%S")
    dst, k = os.path.join(snap_root(d), base), 1
    while os.path.exists(dst):
        if name:
            sys.exit(f"Ảnh chụp '{name}' đã có ({dst}). Chọn tên khác.")
        k += 1
        dst = os.path.join(snap_root(d), f"{base}_{k}")
    os.makedirs(dst)
    for fn in sorted(os.listdir(src)):
        p = os.path.join(src, fn)
        if os.path.isfile(p) and (logs or not fn.startswith("log_")):
            shutil.copy2(p, os.path.join(dst, fn))
    inputs, how = out_inputs(d)
    meta = {"time": now(), "ts": time.time(), "name": os.path.basename(dst), "source": os.path.relpath(src, d),
            "inputs": inputs, "inputs_from": how}
    with open(os.path.join(dst, "meta.json"), "w", encoding="utf-8") as f:
        json.dump(meta, f, ensure_ascii=False, indent=2)
    return dst


# ---------- đọc một thư mục out ----------

def load_out(path):
    summary = read_json(os.path.join(path, "summary.json"))
    if summary is None:
        sys.exit(f"{path} không có summary.json hợp lệ.")
    ms = {}
    p = os.path.join(path, "milestones.csv")
    if os.path.isfile(p):
        with open(p, encoding="utf-8", newline="") as f:
            for r in csv.DictReader(f):
                try:
                    ms[(r["profile"], r["milestone"])] = float(r["play_min"])
                except (KeyError, ValueError, TypeError):
                    continue
    stuck = {}
    p = os.path.join(path, "stuck_points.csv")
    if os.path.isfile(p):
        with open(p, encoding="utf-8", newline="") as f:
            for r in csv.DictReader(f):
                if r.get("profile"):
                    stuck[r["profile"]] = stuck.get(r["profile"], 0) + 1
    return {"summary": summary, "milestones": ms, "stuck": stuck,
            "meta": read_json(os.path.join(path, "meta.json"))}


def resolve_side(arg, d, default):
    """arg: đường dẫn thư mục out/ảnh chụp, hoặc tên ảnh chụp. Trả về (nhãn, đường dẫn)."""
    if arg is None:
        arg = default
    if os.path.isdir(arg) and os.path.isfile(os.path.join(arg, "summary.json")):
        return arg, os.path.abspath(arg)
    if d:
        if arg in ("out", "current"):
            return "out hiện tại", os.path.join(d, SIM, "out")
        p = os.path.join(snap_root(d), arg)
        if os.path.isdir(p):
            return arg, p
    sys.exit(f"Không tìm thấy '{arg}': không phải thư mục out (có summary.json) hay tên ảnh chụp"
             + (f" trong {snap_root(d)}" if d else "") + ".")


def pct(a, b):
    if a is None or b is None:
        return None
    if a == 0:
        return 0.0 if b == 0 else None
    return round((b - a) / a * 100, 1)


def compare(A, B, threshold=10.0):
    """So hai kết quả đã nạp bằng load_out. Trả về dict (dùng cho --json và báo cáo chữ)."""
    sa, sb = A["summary"], B["summary"]
    profiles = [p for p in sa if p != "gate"] + [p for p in sb if p != "gate" and p not in sa]
    order = {p: i for i, p in enumerate(profiles)}
    keys = list(A["milestones"]) + [k for k in B["milestones"] if k not in A["milestones"]]
    keys.sort(key=lambda k: order.get(k[0], len(order)))
    ms = []
    for k in keys:
        a, b = A["milestones"].get(k), B["milestones"].get(k)
        c = pct(a, b)
        moved = (a is None) != (b is None) or (c is not None and abs(c) > threshold) or (c is None and a != b)
        ms.append({"profile": k[0], "milestone": k[1], "before": a, "after": b, "change_pct": c,
                   "changed": a != b, "moved": moved})
    finals = []
    for p in profiles:
        fa = (sa.get(p) or {}).get("final", {})
        fb = (sb.get(p) or {}).get("final", {})
        finals.append({"profile": p,
                       "best_n": [fa.get("best_n"), fb.get("best_n")],
                       "rebirths": [fa.get("rebirths"), fb.get("rebirths")],
                       "play_min": [fa.get("play_min"), fb.get("play_min")],
                       "milestones": [(sa.get(p) or {}).get("milestones"), (sb.get(p) or {}).get("milestones")]})
    ga, gb = sa.get("gate", {}), sb.get("gate", {})
    gate = {"before": ga.get("pass"), "after": gb.get("pass"),
            "off_target": [ga.get("off_target", []), gb.get("off_target", [])],
            "not_reached": [ga.get("not_reached", []), gb.get("not_reached", [])],
            "overflow_profiles": [ga.get("overflow_profiles", []), gb.get("overflow_profiles", [])]}
    stuck = {"total": [ga.get("stuck_points", sum(A["stuck"].values())),
                       gb.get("stuck_points", sum(B["stuck"].values()))],
             "by_profile": {p: [A["stuck"].get(p, 0), B["stuck"].get(p, 0)] for p in profiles}}
    inputs = None
    ia, ib = (A["meta"] or {}).get("inputs"), (B["meta"] or {}).get("inputs")
    if ia is not None and ib is not None:
        inputs = {"changed": sorted(f for f in set(ia) & set(ib) if ia[f] != ib[f]),
                  "added": sorted(set(ib) - set(ia)), "removed": sorted(set(ia) - set(ib))}
    return {"threshold_pct": threshold, "milestones": ms, "finals": finals, "gate": gate, "stuck": stuck,
            "inputs": inputs}


# ---------- báo cáo chữ ----------

def _n(x):
    if x is None:
        return "—"
    if isinstance(x, float):
        return f"{x:g}"
    return str(x)


def _gate(x):
    return {True: "ĐẠT", False: "TRƯỢT"}.get(x, "—")


def report(res, la, lb, show_all=False):
    L = [f"# So sánh sim: {la} → {lb}", ""]
    g = res["gate"]
    L.append(f"**Cổng:** {_gate(g['before'])} → {_gate(g['after'])}"
             + ("" if g["before"] == g["after"] else "  (ĐỔI)"))
    for key, lab in (("off_target", "Lệch mục tiêu"), ("not_reached", "Chưa đạt"),
                     ("overflow_profiles", "Tràn số")):
        a, b = g[key]
        if a or b:
            L.append(f"- {lab}: {len(a)} → {len(b)}" + (f" — sau: {b}" if b else ""))
    s = res["stuck"]
    L.append(f"**Điểm kẹt:** {s['total'][0]} → {s['total'][1]}")
    L.append("")
    L.append("## Cuối kỳ theo hồ sơ")
    L.append("| Hồ sơ | best_n trước | best_n sau | rebirths trước | rebirths sau | điểm kẹt trước | điểm kẹt sau |")
    L.append("|---|---:|---:|---:|---:|---:|---:|")
    for f in res["finals"]:
        st = s["by_profile"].get(f["profile"], [0, 0])
        L.append(f"| {f['profile']} | {_n(f['best_n'][0])} | {_n(f['best_n'][1])} | {_n(f['rebirths'][0])} | "
                 f"{_n(f['rebirths'][1])} | {st[0]} | {st[1]} |")
    L.append("")
    rows = res["milestones"] if show_all else [m for m in res["milestones"] if m["changed"]]
    moved = [m for m in res["milestones"] if m["moved"]]
    L.append(f"## Mốc (phút chơi) — {len(moved)} mốc lệch quá {res['threshold_pct']:g}%"
             + ("" if show_all else f", hiện {len(rows)}/{len(res['milestones'])} mốc có đổi"))
    if rows:
        L.append("| Hồ sơ | Mốc | Trước | Sau | Đổi % | |")
        L.append("|---|---|---:|---:|---:|---|")
        for m in rows:
            c = "—" if m["change_pct"] is None else f"{m['change_pct']:+g}%"
            L.append(f"| {m['profile']} | {m['milestone']} | {_n(m['before'])} | {_n(m['after'])} | {c} | "
                     f"{'**>' + format(res['threshold_pct'], 'g') + '%**' if m['moved'] else ''} |")
    else:
        L.append("Không mốc nào đổi.")
    L.append("")
    inp = res["inputs"]
    L.append("## File đầu vào đã đổi")
    if inp is None:
        L.append("Không rõ (một bên không có meta.json).")
    elif not any(inp.values()):
        L.append("Không file nào đổi.")
    else:
        for key, lab in (("changed", "sửa"), ("added", "thêm"), ("removed", "xoá")):
            for f in inp[key]:
                L.append(f"- {lab}: `{f}`")
    return "\n".join(L) + "\n"


# ---------- bước pipeline bị ảnh hưởng ----------

def stale_steps(d):
    """Các bước lỗi thời theo studio_state.evaluate. None nếu thiết kế chưa có state.json."""
    if not os.path.isfile(os.path.join(d, studio_state.META, "state.json")):
        return None
    st, steps = studio_state.load_state(d), studio_state.load_steps()
    ev = studio_state.evaluate(d, st, steps)
    return [{"id": s["id"], "skill": s["skill"], "note": ev[s["skill"]][1]} for s in steps
            if ev[s["skill"]][0] == "stale"]


def stale_text(rows):
    if rows is None:
        return "## Bước cần chạy lại\nKhông có state.json, không đánh giá được.\n"
    if not rows:
        return "## Bước cần chạy lại\nKhông bước nào lỗi thời.\n"
    return "## Bước cần chạy lại\n" + "\n".join(f"- {r['id']} {r['skill']}: {r['note']}" for r in rows) + "\n"


# ---------- lệnh ----------

def design_or_none(arg):
    if arg:
        return os.path.abspath(arg)
    if os.path.exists(os.path.join("design", ".current")):
        return studio_state.resolve_design(None)
    return None


def cmd_snapshot(a):
    d = studio_state.resolve_design(a.design)
    dst = take_snapshot(d, a.name, a.logs)
    print(f"Đã chụp {os.path.relpath(dst, d)}")


def cmd_compare(a):
    d = design_or_none(a.design)
    if a.A is None:
        snaps = snapshots(d) if d else []
        if not snaps:
            sys.exit("Chưa có ảnh chụp nào. Chạy `sim_diff.py snapshot` trước, hoặc truyền A B.")
        a.A = snaps[-1]
    la, pa = resolve_side(a.A, d, None)
    lb, pb = resolve_side(a.B, d, "out")
    A, B = load_out(pa), load_out(pb)
    if d and os.path.abspath(pb) == os.path.join(d, SIM, "out") and B["meta"] is None:
        B["meta"] = {"inputs": out_inputs(d)[0]}
    res = compare(A, B, a.threshold)
    if a.json:
        print(json.dumps({"before": la, "after": lb, **res}, ensure_ascii=False, indent=2))
    else:
        print(report(res, la, lb, a.all), end="")


def cmd_run(a):
    d = studio_state.resolve_design(a.design)
    sim = os.path.join(d, SIM)
    out = os.path.join(sim, "out")
    before = None
    if os.path.isfile(os.path.join(out, "summary.json")):
        before = take_snapshot(d, None, False)
        print(f"Chụp kết quả cũ: {os.path.relpath(before, d)}", file=sys.stderr)
    else:
        print("Chưa có kết quả cũ trong out/, chỉ chạy sim (không có gì để so).", file=sys.stderr)
    cmd = [sys.executable, os.path.join(SCRIPTS, "sim_core.py"), "--model", os.path.join(sim, "model.py"),
           "--profiles", os.path.join(sim, "profiles.yaml"), "--config", os.path.join(sim, "sim_config.yaml"),
           "--days", str(a.days), "--out", out]
    if a.jobs:
        cmd += ["--jobs", str(a.jobs)]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode:
        sys.stderr.write(r.stdout + r.stderr)
        sys.exit(f"sim_core.py thoát {r.returncode}; out/ có thể dở dang"
                 + (f", bản cũ ở {os.path.relpath(before, d)}." if before else "."))
    record_run(d)
    stale = stale_steps(d)
    if before is None:
        text = "# Chạy sim\nChưa có kết quả trước để so.\n\n" + stale_text(stale)
        res = None
    else:
        A, B = load_out(before), load_out(out)
        B["meta"] = {"inputs": input_hashes(d)}
        res = compare(A, B, a.threshold)
        text = report(res, os.path.basename(before), "out mới", a.all) + "\n" + stale_text(stale)
    with open(os.path.join(sim, "diff.md"), "w", encoding="utf-8") as f:
        f.write(text)
    if a.json:
        print(json.dumps({"before": os.path.basename(before) if before else None, "after": "out",
                          **(res or {}), "stale_steps": stale}, ensure_ascii=False, indent=2))
    else:
        print(text, end="")
        print(f"\n(Đã ghi {os.path.relpath(os.path.join(sim, 'diff.md'), d)})")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    x = sub.add_parser("snapshot"); x.add_argument("--design"); x.add_argument("--name")
    x.add_argument("--logs", action="store_true", help="chép cả log_*.csv")
    for name in ("compare", "run"):
        x = sub.add_parser(name); x.add_argument("--design"); x.add_argument("--json", action="store_true")
        x.add_argument("--all", action="store_true", help="hiện mọi mốc, kể cả mốc không đổi")
        x.add_argument("--threshold", type=float, default=10.0, help="ngưỡng %% coi là lệch đáng kể")
        if name == "compare":
            x.add_argument("A", nargs="?"); x.add_argument("B", nargs="?")
        else:
            x.add_argument("--days", type=int, default=30); x.add_argument("--jobs", type=int, default=0)
    a = p.parse_args()
    {"snapshot": cmd_snapshot, "compare": cmd_compare, "run": cmd_run}[a.cmd](a)


if __name__ == "__main__":
    main()
