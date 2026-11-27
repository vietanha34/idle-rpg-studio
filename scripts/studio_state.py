#!/usr/bin/env python3
"""Quản lý thư mục thiết kế và state.json cho bộ skill `idle`.

  studio_state.py init <slug> [--repo .]          tạo design/<slug>/ từ templates, đặt làm game hiện tại
  studio_state.py status [--design D]             bảng trạng thái 17 bước, bước lỗi thời, bước kế tiếp
  studio_state.py next [--design D]               in id + skill của bước kế tiếp cần chạy (chế độ tuần tự)
  studio_state.py ready [--design D] [--json]     các bước chạy được ngay (phụ thuộc đã xong), để chạy song song
  studio_state.py mode [sequential|parallel|max]  xem hoặc đặt chế độ chạy (ghi vào state.json)
  studio_state.py done <skill> [--design D]       ghi hash đầu vào/đầu ra sau khi skill xong
  studio_state.py approve <skill> [--design D]    ghi người dùng đã duyệt (điểm duyệt)
  studio_state.py skip <skill> [--design D]       ghi bỏ qua một bước tuỳ chọn (17 harness-handoff)
  studio_state.py reset <skill> [--design D]      đánh dấu bước (và mọi bước sau phụ thuộc) cần chạy lại
  studio_state.py decisions [--design D]          gộp mọi nháp .studio/decisions/<skill>.md vào decisions.md
  studio_state.py migrate [--design D]            chuyển thư mục thiết kế bố cục cũ (≤ 0.5.2) sang bố cục mới

Ghi state.json và decisions.md đều đi qua khoá file (design/<slug>/.studio/.lock) để nhiều agent chạy cùng lúc không ghi đè nhau.
`done <skill>` tự gộp nháp .studio/decisions/<skill>.md của bước đó.

Không có --design thì đọc design/.current trong thư mục hiện tại.
"""
import argparse
import contextlib
import datetime as dt
import fnmatch
import glob
import hashlib
import json
import os
import re
import shutil
import sys
import time

import yaml

try:
    import fcntl
    msvcrt = None
except ImportError:  # Windows
    fcntl = None
    try:
        import msvcrt
    except ImportError:
        msvcrt = None

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PIPELINE = os.path.join(ROOT, "references", "pipeline.yaml")
TEMPLATE = os.path.join(ROOT, "templates", "design")
META = ".studio"   # trạng thái nội bộ: state.json, khoá, nháp quyết định
SUBDIRS = ["output/gdd", "output/excel", "output/handoff", "data",
           "steps/01_vision", "steps/02_story", "steps/03_loop", "steps/04_heroes", "steps/05_arsenal",
           "steps/06_formulas", "steps/07_progression", "steps/08_economy", "steps/09_monetization",
           "steps/10_sim/out", "steps/11_journey", "steps/12_liveops", "steps/13_analytics", "steps/14_art",
           "steps/15_review", META + "/decisions"]
# Bố cục cũ (≤ 0.5.2) -> mới, cho lệnh migrate.
MIGRATE = [("01_vision", "steps/01_vision"), ("02_story", "steps/02_story"), ("03_loop", "steps/03_loop"),
           ("04_heroes", "steps/04_heroes"), ("05_arsenal", "steps/05_arsenal"), ("06_formulas", "steps/06_formulas"),
           ("07_progression", "steps/07_progression"), ("08_economy", "steps/08_economy"),
           ("09_monetization", "steps/09_monetization"), ("sim", "steps/10_sim"), ("journey", "steps/11_journey"),
           ("art", "steps/14_art"), ("review", "steps/15_review"), ("gdd", "output/gdd"),
           ("exports", "output/excel"), ("handoff", "output/handoff"), ("decisions", META + "/decisions"),
           ("state.json", META + "/state.json")]
OPS_LIVE = ("LiveOpsCalendar.csv", "liveops.md")
MODES = ("sequential", "parallel", "max")
IGNORE = {"README.md"}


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


LOCK_TIMEOUT = float(os.environ.get("IDLE_LOCK_TIMEOUT", "120"))   # giây chờ khoá trước khi báo lỗi


def _try_lock(f):
    """Khoá không chờ; True nếu lấy được. Không có fcntl/msvcrt thì coi như lấy được."""
    try:
        if fcntl:
            fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
        elif msvcrt:
            f.seek(0)
            msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)
        return True
    except OSError:
        return False


def _unlock(f):
    try:
        if fcntl:
            fcntl.flock(f, fcntl.LOCK_UN)
        elif msvcrt:
            f.seek(0)
            msvcrt.locking(f.fileno(), msvcrt.LK_UNLCK, 1)
    except OSError:
        pass


def _pid_alive(pid):
    try:
        os.kill(pid, 0)
        return True
    except ProcessLookupError:
        return False
    except (PermissionError, OSError):
        return True


def lock_holder(d):
    """Thông tin tiến trình đang (hoặc vừa) giữ khoá: dict pid, since, cmd; {} nếu không có."""
    p = os.path.join(d, META, ".lock")
    try:
        info = json.loads(open(p, encoding="utf-8").read() or "{}")
    except (OSError, ValueError):
        return {}
    if info.get("pid"):
        info["alive"] = _pid_alive(int(info["pid"]))
    return info


@contextlib.contextmanager
def locked(d, timeout=None):
    """Khoá độc quyền cho thao tác đọc-sửa-ghi state.json / decisions.md.

    Hệ điều hành tự nhả khoá khi tiến trình giữ khoá chết, nên phiên bị tắt giữa chừng không làm kẹt. Nếu một
    tiến trình còn sống giữ khoá quá `timeout` giây (IDLE_LOCK_TIMEOUT, mặc định 120), lệnh dừng và báo ai giữ."""
    timeout = LOCK_TIMEOUT if timeout is None else timeout
    os.makedirs(os.path.join(d, META), exist_ok=True)
    path = os.path.join(d, META, ".lock")
    f = open(path, "a+", encoding="utf-8")
    start = time.monotonic()
    try:
        while not _try_lock(f):
            if time.monotonic() - start > timeout:
                h = lock_holder(d)
                who = (f"pid {h.get('pid')} ({'còn chạy' if h.get('alive') else 'đã dừng'}), từ {h.get('since')}, "
                       f"lệnh: {h.get('cmd')}") if h else "không rõ"
                sys.exit(f"Chờ khoá {path} quá {timeout:.0f} s. Đang giữ: {who}. Đợi lệnh đó xong, hoặc dừng nó "
                         "rồi chạy lại; tăng thời gian chờ bằng IDLE_LOCK_TIMEOUT.")
            time.sleep(0.1)
        f.seek(0)
        f.truncate()
        f.write(json.dumps({"pid": os.getpid(), "since": now(), "cmd": " ".join(sys.argv[1:3])}))
        f.flush()
        yield
    finally:
        _unlock(f)
        f.close()


def reads_of(s):
    return s["reads"], list(s["writes"]) + list(s.get("reads_exclude") or [])


def load_state(d):
    p = os.path.join(d, META, "state.json")
    if not os.path.exists(p):
        if os.path.exists(os.path.join(d, "state.json")):
            sys.exit(f"{d} dùng bố cục thư mục cũ. Chạy `studio_state.py migrate --design {d}` để chuyển sang bố cục mới.")
        sys.exit(f"Không có {p}. Chạy `init` trước.")
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def save_state(d, st):
    st["updated"] = now()
    tmp = os.path.join(d, META, "state.json.tmp")
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(st, f, ensure_ascii=False, indent=2)
    os.replace(tmp, os.path.join(d, META, "state.json"))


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
        if rec.get("status") == "skipped":
            res[s["skill"]] = ("skipped", "đã bỏ qua; chạy khi cần (bước tuỳ chọn)")
            continue
        if rec.get("status") != "done":
            res[s["skill"]] = ("optional", "tuỳ chọn, chạy khi người dùng yêu cầu") if s.get("optional") else ("todo", "")
            continue
        ins = files_for(d, *reads_of(s))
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
    if os.path.exists(os.path.join(d, META, "state.json")) or os.path.exists(os.path.join(d, "state.json")):
        sys.exit(f"{d} đã có state.json, không ghi đè.")
    os.makedirs(d, exist_ok=True)
    for sub in SUBDIRS:
        os.makedirs(os.path.join(d, sub), exist_ok=True)
    for name in os.listdir(TEMPLATE):
        dst = os.path.join(d, name)
        if not os.path.exists(dst):
            shutil.copy(os.path.join(TEMPLATE, name), dst)
    with open(os.path.join(d, META, "decisions", "_mau.md.txt"), "w", encoding="utf-8") as f:
        f.write(DRAFT_HINT)
    st = {"slug": a.slug, "created": now(), "plugin_root": ROOT, "steps": {}}
    save_state(d, st)
    with open(os.path.join(a.repo, "design", ".current"), "w", encoding="utf-8") as f:
        f.write(a.slug + "\n")
    print(f"Đã tạo {d}")


def cmd_status(a):
    d = resolve_design(a.design)
    st, steps = load_state(d), load_steps()
    ev = evaluate(d, st, steps)
    icon = {"todo": "○", "done": "✓", "stale": "!", "needs_approval": "?", "optional": "·", "skipped": "-"}
    print(f"Game: {st['slug']}  ({d})")
    for s in steps:
        status, note = ev[s["skill"]]
        print(f" {icon[status]} {s['id']} {s['stage']} {s['skill']:<16} {status:<15} {note}")
    nxt = next_step(ev, steps)
    print("Bước kế tiếp:", f"{nxt['id']} {nxt['skill']}" if nxt else "không còn, mọi bước bắt buộc đã xong")
    opt = [s for s in steps if s.get("optional") and ev[s["skill"]][0] != "done"]
    if opt:
        print("Bước tuỳ chọn:", ", ".join(f"{s['id']} {s['skill']} ({ev[s['skill']][0]})" for s in opt))
    rd = ready_steps(ev, steps)
    print(f"Chế độ chạy: {st.get('run_mode', 'chưa chọn')}. Chạy được ngay:",
          ", ".join(f"{s['id']} {s['skill']}" for s in rd) or "-")


def required_done(ev, steps):
    return all(ev[s["skill"]][0] == "done" for s in steps if not s.get("optional"))


def next_step(ev, steps):
    for s in steps:
        if s.get("optional"):
            continue
        if ev[s["skill"]][0] != "done":
            return s
    return None


def ready_steps(ev, steps):
    """Bước chạy được ngay: chưa xong (todo/stale) và mọi bước trong `after` đã `done`.
    Bước chờ duyệt (needs_approval) chặn mọi bước phía sau nó."""
    by_id = {s["id"]: s for s in steps}
    out = []
    for s in steps:
        if s.get("optional") or ev[s["skill"]][0] not in ("todo", "stale"):
            continue
        if all(ev[by_id[x]["skill"]][0] == "done" for x in s.get("after", [])):
            out.append(s)
    return out


def cmd_ready(a):
    d = resolve_design(a.design)
    st, steps = load_state(d), load_steps()
    ev = evaluate(d, st, steps)
    rd = ready_steps(ev, steps)
    waiting = [s for s in steps if ev[s["skill"]][0] == "needs_approval"]
    if a.json:
        print(json.dumps({"mode": st.get("run_mode", "sequential"),
                          "ready": [{"id": s["id"], "skill": s["skill"], "status": ev[s["skill"]][0],
                                     "main_thread": bool(s.get("ask_user") or s.get("approval")),
                                     "inner_parallel": s.get("inner_parallel")} for s in rd],
                          "needs_approval": [s["skill"] for s in waiting],
                          "all_done": required_done(ev, steps),
                          "optional": [{"id": s["id"], "skill": s["skill"], "status": ev[s["skill"]][0]}
                                       for s in steps if s.get("optional")]}, ensure_ascii=False))
        return
    for s in waiting:
        print(f"? {s['id']} {s['skill']} chờ duyệt")
    for s in rd:
        tag = " [luồng chính]" if s.get("ask_user") or s.get("approval") else ""
        print(f"{s['id']} {s['skill']}{tag}")
    if not rd and not waiting:
        print("done" if required_done(ev, steps) else "không có bước nào sẵn sàng")


def cmd_mode(a):
    d = resolve_design(a.design)
    with locked(d):
        st = load_state(d)
        if a.value:
            st["run_mode"] = a.value
            save_state(d, st)
    print(st.get("run_mode", "chưa chọn (mặc định sequential)"))


DRAFT_HINT = """<!-- Nháp quyết định của một bước. `studio_state.py done <skill>` gộp vào decisions.md rồi chuyển file vào .studio/decisions/merged/.
## PROPOSED
| Hằng / quy tắc | Giá trị đề xuất | Lý do | Giá trị thật có thể nằm ở | Skill |
## D
- YYYY-MM-DD · skill · quyết định · lý do · nguồn · duyệt bởi
-->
"""


def merge_decisions(d, only=None):
    """Gộp nháp .studio/decisions/<skill>.md vào decisions.md: dòng bảng của mục PROPOSED chèn vào bảng PROPOSED,
    dòng '- ' của mục D đánh số D-xxx tiếp theo. Gọi khi đang giữ khoá."""
    ddir = os.path.join(d, META, "decisions")
    if not os.path.isdir(ddir):
        return 0, 0
    main = os.path.join(d, "decisions.md")
    text = open(main, encoding="utf-8").read() if os.path.exists(main) else "# Nhật ký quyết định\n\n## PROPOSED chờ duyệt\n\n## D-entry\n"
    nums = [int(x) for x in re.findall(r"^- D-(\d{3,})", re.sub(r"<!--.*?-->", "", text, flags=re.S), flags=re.M)]
    nxt = max(nums, default=0) + 1
    n_p = n_d = 0
    for fn in sorted(os.listdir(ddir)):
        if not fn.endswith(".md") or (only and fn != only + ".md"):
            continue
        sec, props, ds = None, [], []
        for line in open(os.path.join(ddir, fn), encoding="utf-8"):
            t = line.rstrip("\n")
            if t.startswith("<!--") or t.startswith("-->"):
                continue
            if t.startswith("## "):
                sec = "P" if "PROPOSED" in t.upper() else "D"
                continue
            if sec == "P" and t.startswith("|") and not set(t) <= set("|- :") and "Hằng / quy tắc" not in t:
                props.append(t)
            elif sec == "D" and t.startswith("- "):
                ds.append(f"- D-{nxt:03d} · {t[2:].strip()}")
                nxt += 1
        if props:
            lines = text.split("\n")
            i = next((k for k, x in enumerate(lines) if x.startswith("## PROPOSED")), None)
            if i is None:
                lines += ["", "## PROPOSED chờ duyệt", ""]
                i = len(lines) - 2
            j = i + 1
            while j < len(lines) and not lines[j].startswith("## "):
                j += 1
            while j > i + 1 and lines[j - 1].strip() == "":
                j -= 1
            lines[j:j] = props
            text = "\n".join(lines)
        if ds:
            text = text.rstrip("\n") + "\n" + "\n".join(ds) + "\n"
        n_p, n_d = n_p + len(props), n_d + len(ds)
        os.makedirs(os.path.join(ddir, "merged"), exist_ok=True)
        dst, k = os.path.join(ddir, "merged", f"{now().replace(':', '')}_{fn}"), 1
        while os.path.exists(dst):
            dst, k = os.path.join(ddir, "merged", f"{now().replace(':', '')}_{k}_{fn}"), k + 1
        os.replace(os.path.join(ddir, fn), dst)
    with open(main, "w", encoding="utf-8") as f:
        f.write(text)
    return n_p, n_d


def cmd_decisions(a):
    d = resolve_design(a.design)
    with locked(d):
        n_p, n_d = merge_decisions(d)
    print(f"Gộp {n_p} PROPOSED, {n_d} D-entry vào decisions.md.")


def cmd_next(a):
    d = resolve_design(a.design)
    st, steps = load_state(d), load_steps()
    nxt = next_step(evaluate(d, st, steps), steps)
    print(f"{nxt['id']} {nxt['skill']}" if nxt else "done")


def cmd_done(a):
    d = resolve_design(a.design)
    with locked(d):
        _done(d, a)


def _done(d, a):
    st, steps = load_state(d), load_steps()
    s = step_by_skill(steps, a.skill)
    outs = files_for(d, s["writes"])
    if not outs:
        sys.exit(f"Skill {s['skill']} chưa ghi file nào khớp {s['writes']}.")
    n_p, n_d = merge_decisions(d, only=s["skill"])
    ins = files_for(d, *reads_of(s))
    prev = st["steps"].get(s["skill"], {})
    st["steps"][s["skill"]] = {
        "status": "done", "done_at": now(), "inputs": ins, "outputs": outs,
        "input_hash": digest(d, ins), "output_hash": digest(d, outs),
        "approved": prev.get("approved", False) and prev.get("output_hash") == digest(d, outs),
    }
    save_state(d, st)
    print(f"{s['id']} {s['skill']}: ghi {len(outs)} file đầu ra, {len(ins)} file đầu vào; "
          f"gộp {n_p} PROPOSED, {n_d} D-entry.")


def cmd_approve(a):
    d = resolve_design(a.design)
    with locked(d):
        _approve(d, a)


def _approve(d, a):
    st, steps = load_state(d), load_steps()
    s = step_by_skill(steps, a.skill)
    rec = st["steps"].get(s["skill"])
    if not rec or rec.get("status") != "done":
        sys.exit("Bước chưa xong, chưa duyệt được.")
    rec["approved"], rec["approved_at"] = True, now()
    save_state(d, st)
    print(f"{s['id']} {s['skill']}: đã ghi duyệt.")


def cmd_skip(a):
    """Ghi người dùng chọn không chạy một bước tuỳ chọn (để không hỏi lại)."""
    d = resolve_design(a.design)
    with locked(d):
        st, steps = load_state(d), load_steps()
        s = step_by_skill(steps, a.skill)
        if not s.get("optional"):
            sys.exit(f"{s['skill']} không phải bước tuỳ chọn.")
        if st["steps"].get(s["skill"], {}).get("status") != "done":
            st["steps"][s["skill"]] = {"status": "skipped", "skipped_at": now()}
            save_state(d, st)
        print(f"{s['id']} {s['skill']}: bỏ qua. Chạy lại khi cần.")


def cmd_reset(a):
    d = resolve_design(a.design)
    with locked(d):
        _reset(d, a)


def _reset(d, a):
    st, steps = load_state(d), load_steps()
    s = step_by_skill(steps, a.skill)
    st["steps"].pop(s["skill"], None)
    save_state(d, st)
    print(f"{s['id']} {s['skill']}: đặt lại. Các bước sau sẽ hiện 'stale' khi đầu vào của chúng đổi.")


def cmd_migrate(a):
    """Chuyển thư mục thiết kế từ bố cục cũ (≤ 0.5.2) sang bố cục mới. Không đổi nội dung file."""
    d = resolve_design(a.design)
    if os.path.exists(os.path.join(d, META, "state.json")):
        sys.exit(f"{d} đã ở bố cục mới.")
    if not os.path.exists(os.path.join(d, "state.json")):
        sys.exit(f"{d} không có state.json.")
    os.makedirs(os.path.join(d, META), exist_ok=True)
    moved = []
    for old, new in MIGRATE:
        src, dst = os.path.join(d, old), os.path.join(d, new)
        if not os.path.exists(src):
            continue
        if os.path.exists(dst) and os.path.isdir(dst) and not os.listdir(dst):
            os.rmdir(dst)
        if os.path.exists(dst):
            sys.exit(f"{new} đã tồn tại, dừng để không ghi đè. Đã chuyển: {moved}")
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        shutil.move(src, dst)
        moved.append(f"{old} -> {new}")
    ops = os.path.join(d, "ops")
    if os.path.isdir(ops):
        for fn in os.listdir(ops):
            sub = "steps/12_liveops" if fn.startswith(OPS_LIVE) else "steps/13_analytics"
            os.makedirs(os.path.join(d, sub), exist_ok=True)
            shutil.move(os.path.join(ops, fn), os.path.join(d, sub, fn))
            moved.append(f"ops/{fn} -> {sub}/{fn}")
        os.rmdir(ops)
    for f in (".lock", "state.json.tmp"):
        if os.path.exists(os.path.join(d, f)):
            os.remove(os.path.join(d, f))
    for sub in SUBDIRS:
        os.makedirs(os.path.join(d, sub), exist_ok=True)
    cfg = os.path.join(d, "steps", "10_sim", "sim_config.yaml")
    if os.path.exists(cfg):   # sim xuống thêm một cấp: ../data/ -> ../../data/
        t = open(cfg, encoding="utf-8").read()
        t2 = re.sub(r"(?<![./])\.\./data/", "../../data/", t)
        if t2 != t:
            open(cfg, "w", encoding="utf-8").write(t2)
            moved.append("steps/10_sim/sim_config.yaml: ../data/ -> ../../data/")
    readme = os.path.join(d, "README.md")
    if not os.path.exists(readme):
        shutil.copy(os.path.join(TEMPLATE, "README.md"), readme)
    with locked(d):   # nội dung không đổi, chỉ đổi đường dẫn: tính lại hash cho các bước đã xong
        st, steps = load_state(d), load_steps()
        for s in steps:
            rec = st["steps"].get(s["skill"])
            if rec and rec.get("status") == "done":
                rec["input_hash"] = digest(d, files_for(d, *reads_of(s)))
                rec["output_hash"] = digest(d, files_for(d, s["writes"]))
        save_state(d, st)
    print("\n".join(moved))
    print("Xong. Các bước đã xong giữ nguyên trạng thái. Nội dung bên trong file (ví dụ đường dẫn trong GDD, "
          "prompt bàn giao) vẫn ghi đường dẫn cũ cho tới khi chạy lại bước đó.")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    i = sub.add_parser("init"); i.add_argument("slug"); i.add_argument("--repo", default=".")
    for name in ("status", "next", "decisions", "migrate"):
        x = sub.add_parser(name); x.add_argument("--design")
    x = sub.add_parser("ready"); x.add_argument("--design"); x.add_argument("--json", action="store_true")
    x = sub.add_parser("mode"); x.add_argument("value", nargs="?", choices=MODES); x.add_argument("--design")
    for name in ("done", "approve", "reset", "skip"):
        x = sub.add_parser(name); x.add_argument("skill"); x.add_argument("--design")
    a = p.parse_args()
    {"init": cmd_init, "status": cmd_status, "next": cmd_next, "done": cmd_done, "ready": cmd_ready,
     "mode": cmd_mode, "decisions": cmd_decisions, "approve": cmd_approve, "reset": cmd_reset,
     "migrate": cmd_migrate, "skip": cmd_skip}[a.cmd](a)


if __name__ == "__main__":
    main()
