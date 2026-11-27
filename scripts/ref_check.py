#!/usr/bin/env python3
"""Kiểm tra một bộ tham chiếu (hoặc bộ khởi đầu) trước khi dùng: bản kê, đường dẫn, model, bảng, ghi chú.

  ref_check.py [<dir|zip>] [--genre g] [--sim] [--json]

Không truyền đường dẫn thì kiểm bộ đang dùng (IDLE_REF hoặc design/.ref). --genre: kiểu game của thiết kế
(thiếu thì đọc design/<slug>/steps/01_vision/answers.yaml, rồi kiểu mặc định). --sim: chạy thử simulator
1 ngày với hồ sơ f2p_active. Thoát 1 nếu có lỗi (ERR); cảnh báo (WARN) không làm hỏng.
"""
import argparse
import csv
import json
import os
import subprocess
import sys
import tempfile

import yaml

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ref import MANIFEST, PLUGIN, genres, load_manifest, open_pack, pack_genres, resolve_ref  # noqa: E402

KINDS = ("idle_reference_pack", "idle_starter_pack")
PATH_KEYS = ("rules", "notes_dir", "handbook", "prompt_template", "glossary_seed", "start_here")
# Hàm/hằng default_model.py gọi trong rules_ref (tên chuẩn; bộ đổi tên qua model.api).
CONTRACT = {
    "defense_shooter": ["new_state", "sig", "levels_of", "stage_health", "boss_health", "stage_money", "on_win",
                        "on_fail", "STAGE_CLEAR_DELAY", "buy_all_affordable", "draw", "merge", "grade_of",
                        "draw_cost", "rebirth_price", "rebirth_value", "rebirth_gain", "do_rebirth", "is_open",
                        "open_value", "CONTENTS_OPEN", "offline_time_per_clear", "offline_run"],
    "resource_depletion": [],      # mọi hàm là tuỳ chọn, thiếu thì model dùng công thức mặc định
    "hero_squad": [],
}
HOOKS = {"resource_depletion": ["node_hp", "node_value", "upgrade_cost", "upgrade_value", "worker_cost",
                                "rebirth_gain", "rebirth_price", "rebirth_value", "tool_mult", "chain_rate"],
         "hero_squad": ["stage_power", "stage_reward", "level_cost", "level_cap", "hero_power", "star_cost",
                        "summon_rarity"]}
COLUMNS = {"weapon": ["id", "atk_damage", "atk_speed"],
           "wave": ["stage", "level", "wave_count", "wave_duration", "enemy_count", "enemy_hp_mul",
                    "enemy_money_mul", "boss_hp_mul"]}


class Report:
    def __init__(self):
        self.rows = []

    def add(self, level, what, detail=""):
        self.rows.append({"level": level, "what": what, "detail": detail})

    ok = lambda self, w, d="": self.add("OK", w, d)            # noqa: E731
    warn = lambda self, w, d="": self.add("WARN", w, d)        # noqa: E731
    err = lambda self, w, d="": self.add("ERR", w, d)          # noqa: E731

    @property
    def errors(self):
        return [r for r in self.rows if r["level"] == "ERR"]


def _path(m, rel):
    return os.path.join(m["_root"], rel)


def _game_genre():
    cur = os.path.join("design", ".current")
    if os.path.isfile(cur):
        slug = open(cur, encoding="utf-8").read().strip()
        p = os.path.join("design", slug, "steps", "01_vision", "answers.yaml")
        if os.path.isfile(p):
            a = yaml.safe_load(open(p, encoding="utf-8")) or {}
            g = (a.get("gameplay") or {}).get("genre") or a.get("gameplay.genre")
            if g:
                return g
    return None


def _probe_module(path, names, api):
    """Nạp rules_ref trong tiến trình con (tránh chạy code lạ trong tiến trình này); trả về tên còn thiếu."""
    code = ("import importlib.util,json,sys\n"
            "s=importlib.util.spec_from_file_location('rules_ref',sys.argv[1]);m=importlib.util.module_from_spec(s)\n"
            "sys.path.insert(0,__import__('os').path.dirname(sys.argv[1]));s.loader.exec_module(m)\n"
            "print(json.dumps([n for n in json.loads(sys.argv[2]) if not hasattr(m,n)]))")
    real = [api.get(n, n) for n in names]
    r = subprocess.run([sys.executable, "-I", "-c", code, path, json.dumps(real)], capture_output=True, text=True,
                       timeout=60)
    if r.returncode:
        return None, (r.stderr.strip().splitlines() or ["lỗi khi nạp"])[-1]
    return json.loads(r.stdout), ""


def check(root, genre=None, sim=False):
    rep = Report()
    if not root or not os.path.isfile(os.path.join(root, MANIFEST)):
        rep.err(MANIFEST, f"không thấy {MANIFEST} trong {root}")
        return rep, {}
    try:
        m = load_manifest(root)
    except yaml.YAMLError as e:
        rep.err(MANIFEST, f"YAML lỗi: {e}")
        return rep, {}
    rep.ok(MANIFEST, f"{m.get('name', '?')} ({root})")

    if m.get("kind") not in KINDS:
        rep.err("kind", f"cần một trong {KINDS}, đang là {m.get('kind')!r}")
    if m.get("format") != 1:
        rep.warn("format", f"plugin đọc format 1, bộ ghi {m.get('format')!r}")
    if not m.get("name"):
        rep.warn("name", "thiếu tên bộ")

    known = genres()["genres"]
    pg = pack_genres(m)
    bad = [g for g in pg if g not in known]
    if bad:
        rep.err("genre", f"kiểu không có trong references/genres.yaml: {bad}; có: {list(known)}")
    else:
        rep.ok("genre", ", ".join(pg) + ("" if "genre" in m else " (mặc định, ref.yaml không ghi)"))
    genre = genre or _game_genre()
    match = genre is None or genre in pg
    if genre and not match:
        rep.warn("genre", f"thiết kế là {genre}: bộ chỉ dùng để tham khảo, simulator dùng model của {genre} "
                          "(rules.md §1.6)")

    for k in PATH_KEYS:
        v = m.get(k)
        if v and not os.path.exists(_path(m, v)):
            rep.err(k, f"không có {v}")
        elif v:
            rep.ok(k, v)
    for d in m.get("data_dirs") or []:
        if not os.path.isdir(_path(m, d)):
            rep.err("data_dirs", f"không có thư mục {d}")

    skills = sorted(x for x in os.listdir(os.path.join(PLUGIN, "skills")) if not x.startswith("."))
    notes = []
    if m.get("notes_dir") and os.path.isdir(_path(m, m["notes_dir"])):
        notes = sorted(f[:-3] for f in os.listdir(_path(m, m["notes_dir"]))
                       if f.endswith(".md") and f[:-3].lower() != "readme" and not f.startswith("_"))
        unknown = [n for n in notes if n not in skills]
        if unknown:
            rep.warn("notes_dir", f"ghi chú không khớp skill nào (sai tên?): {unknown}")
        rep.ok("notes_dir", f"{len(notes)} ghi chú")

    if m.get("glossary_seed") and os.path.isfile(_path(m, m["glossary_seed"])):
        try:
            yaml.safe_load(open(_path(m, m["glossary_seed"]), encoding="utf-8"))
        except yaml.YAMLError as e:
            rep.err("glossary_seed", f"YAML lỗi: {e}")

    model = m.get("model") or {}
    api = model.get("api") or {}
    rr = model.get("rules_ref")
    model_ok = False
    if rr:
        p = _path(m, rr)
        if not os.path.isfile(p):
            rep.err("model.rules_ref", f"không có {rr}")
        else:
            for g in pg:
                if g not in known:
                    continue
                need = CONTRACT.get(g, [])
                missing, e = _probe_module(p, need + HOOKS.get(g, []), api)
                if missing is None:
                    rep.err("model.rules_ref", f"không nạp được: {e}")
                    break
                miss_need = [n for n in need if api.get(n, n) in missing]
                if miss_need:
                    rep.err("model.rules_ref", f"{g}: thiếu {miss_need} (đổi tên qua model.api nếu bộ dùng tên khác)")
                else:
                    model_ok = True
                    hooks = [h for h in HOOKS.get(g, []) if api.get(h, h) not in missing]
                    rep.ok("model.rules_ref", f"{g}: đủ giao kèo" + (f"; thay {len(hooks)}/{len(HOOKS[g])} hàm: "
                                                                     f"{', '.join(hooks)}" if g in HOOKS else ""))
            try:   # chạy self-check của file (ca kiểm hoặc assert ở __main__)
                r = subprocess.run([sys.executable, "-I", p], capture_output=True, text=True, timeout=120,
                                   cwd=os.path.dirname(p))
                tail = (r.stdout.strip().splitlines() or [""])[-1][:120]
                (rep.ok if r.returncode == 0 else rep.err)("model.rules_ref self-check",
                                                           tail if r.returncode == 0 else
                                                           (r.stderr.strip().splitlines() or [tail])[-1][:200])
            except subprocess.TimeoutExpired:
                rep.warn("model.rules_ref self-check", "quá 120 s, bỏ qua")
    elif model.get("oracle"):
        rep.ok("model.rules_ref", "không có hàm cho simulator (bộ có oracle: công thức tham chiếu cho skill 06)")
    else:
        rep.warn("model.rules_ref", "không có: simulator dùng bộ khởi đầu hoặc công thức mặc định của kiểu game")
    o = model.get("oracle")
    if o and not os.path.isfile(_path(m, o)):
        rep.err("model.oracle", f"không có {o}")
    elif o:
        r = subprocess.run([sys.executable, "-I", _path(m, o)], capture_output=True, text=True, timeout=120,
                           cwd=os.path.dirname(_path(m, o)))
        (rep.ok if r.returncode == 0 else rep.err)("model.oracle self-check",
                                                   ((r.stdout.strip().splitlines() or [""])[-1] if r.returncode == 0
                                                    else (r.stderr.strip().splitlines() or ["lỗi"])[-1])[:200])
    for k in ("cases", "sim_config", "formulas"):
        v = model.get(k)
        if v and not os.path.isfile(_path(m, v)):
            rep.err(f"model.{k}", f"không có {v}")
        elif v and k == "sim_config":
            try:
                yaml.safe_load(open(_path(m, v), encoding="utf-8"))
                rep.ok("model.sim_config", v)
            except yaml.YAMLError as e:
                rep.err("model.sim_config", f"YAML lỗi: {e}")
        elif v and k == "cases":
            try:
                json.load(open(_path(m, v), encoding="utf-8"))
                rep.ok("model.cases", v)
            except ValueError as e:
                rep.err("model.cases", f"JSON lỗi: {e}")

    cols = m.get("columns") or {}
    for k, v in (m.get("tables") or {}).items():
        p = _path(m, v)
        if not os.path.isfile(p):
            rep.err(f"tables.{k}", f"không có {v}")
            continue
        try:
            with open(p, encoding="utf-8-sig", newline="") as f:
                rd = csv.DictReader(f)
                head, n = rd.fieldnames or [], sum(1 for _ in rd)
        except (OSError, UnicodeDecodeError, csv.Error) as e:
            rep.err(f"tables.{k}", f"không đọc được: {e}")
            continue
        need = COLUMNS.get(k, [])
        miss = [c for c in need if not any(x in head for x in (c, (cols.get(k) or {}).get(c), "_" + c))]
        (rep.err if miss else rep.ok)(f"tables.{k}", f"thiếu cột {miss} (khai báo trong columns.{k})" if miss
                                      else f"{n} dòng")

    orig = m.get("originality")
    if m.get("kind") == "idle_reference_pack" and not (orig and orig.get("banned_terms")):
        rep.warn("originality", "không có banned_terms: originality_scan không chặn được tên của game mẫu")

    if sim and (match or genre is None):
        _smoke(rep, root, genre or pg[0])

    uses = {"model": model_ok, "notes": notes, "match": match, "genre": genre, "sim_config": bool(model.get("sim_config")),
            "builtin": all(not CONTRACT.get(g) for g in pg if g in known)}
    return rep, uses


def _smoke(rep, root, genre):
    g = genres()["genres"][genre]
    with tempfile.TemporaryDirectory() as tmp:
        cfg = os.path.join(tmp, "sim_config.yaml")
        base = yaml.safe_load(open(os.path.join(PLUGIN, g["sim_config"]), encoding="utf-8")) or {}
        base = {k: v for k, v in base.items() if k not in ("rules_ref", "tables", "targets")}
        base["genre"] = genre
        yaml.safe_dump(base, open(cfg, "w", encoding="utf-8"), allow_unicode=True)
        prof = os.path.join(tmp, "profiles.yaml")
        yaml.safe_dump({"profiles": {"f2p_active": {"sessions_per_day": 4, "session_minutes": 30}}}, open(prof, "w"))
        r = subprocess.run([sys.executable, os.path.join(PLUGIN, "scripts", "sim_core.py"), "--model",
                            os.path.join(PLUGIN, g["sim_model"]), "--profiles", prof, "--config", cfg, "--days", "1",
                            "--out", os.path.join(tmp, "out"), "--ref", root, "--jobs", "1"],
                           capture_output=True, text=True, timeout=300)
        if r.returncode:
            rep.err("sim 1 ngày", (r.stderr.strip().splitlines() or ["lỗi"])[-1][:200])
            return
        s = json.load(open(os.path.join(tmp, "out", "summary.json"), encoding="utf-8"))
        fin = s["f2p_active"]["final"]
        (rep.warn if fin.get("overflow") else rep.ok)("sim 1 ngày", f"f2p_active tới vị trí {fin.get('best_n')}, "
                                                      f"{fin.get('rebirths')} lần Rebirth, {s['f2p_active']['milestones']} mốc"
                                                      + (", tràn số" if fin.get("overflow") else ""))


def uses_summary(uses):
    """Bộ dùng được cho bước nào (theo ghi chú có sẵn và model)."""
    if not uses:
        return []
    out = []
    if uses["match"]:
        if uses["model"]:
            how = "dùng rules_ref của bộ"
        elif uses["builtin"]:
            how = "dùng công thức mặc định của model kiểu game"
        else:
            how = "không có rules_ref chạy được, dùng bộ khởi đầu"
        if uses["sim_config"]:
            how += ", sim_config của bộ làm giá trị nền"
        out.append("06 formulas / 10 simulator: " + how)
    else:
        out.append(f"khác kiểu game {uses['genre']}: mọi bước chỉ tham khảo")
    if uses["notes"]:
        out.append("ghi chú cho: " + ", ".join(uses["notes"]))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("path", nargs="?")
    ap.add_argument("--genre")
    ap.add_argument("--sim", action="store_true")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    root = open_pack(a.path) if a.path else resolve_ref()
    if not root and not a.path:
        sys.exit("Không có bộ tham chiếu đang dùng. Truyền đường dẫn: ref.py check <dir|zip>")
    rep, uses = check(root or a.path, a.genre, a.sim)
    if a.json:
        print(json.dumps({"rows": rep.rows, "uses": uses_summary(uses), "ok": not rep.errors}, ensure_ascii=False,
                         indent=2))
    else:
        for r in rep.rows:
            print(f"{r['level']:<4} {r['what']}: {r['detail']}")
        for u in uses_summary(uses):
            print("->", u)
        print(f"\n{len(rep.errors)} lỗi, {sum(r['level'] == 'WARN' for r in rep.rows)} cảnh báo.")
    sys.exit(1 if rep.errors else 0)


if __name__ == "__main__":
    main()
