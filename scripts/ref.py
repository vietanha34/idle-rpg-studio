#!/usr/bin/env python3
"""Bộ tham chiếu ($REF) cho bộ skill `idle`.

Bộ tham chiếu là một thư mục (hoặc file .zip) có `ref.yaml` ở gốc: công thức, bảng số, ghi chú cho từng
skill của một game mẫu đã phân tích. Plugin không chứa bộ nào; người dùng trỏ tới bộ của mình.

  ref.py path                 in đường dẫn tuyệt đối của bộ đang dùng (trống nếu không dùng)
  ref.py show                 tóm tắt bản kê ref.yaml
  ref.py set <dir|zip> [--repo .]   kiểm tra rồi ghi vào design/.ref (zip được giải nén cạnh file zip)
  ref.py none [--repo .]      ghi "none": thiết kế không dùng bộ tham chiếu
  ref.py get <khóa.con>       in đường dẫn tuyệt đối của một mục (vd. model.rules_ref, tables.weapon)
  ref.py note <skill>         in đường dẫn skill_notes/<skill>.md nếu có
  ref.py starter [--genre g]  in đường dẫn bộ khởi đầu của kiểu game (dùng khi không có bộ cùng kiểu)
  ref.py check [<dir|zip>] [--genre g] [--sim] [--json]   kiểm tra bộ (scripts/ref_check.py)
  ref.py rea-request --game "<tên>" --genre g [--apk p] [--out dir] [--stdout]
                              điền templates/ref_pack/REA_REQUEST.md (yêu cầu REA xuất bộ theo
                              references/ref_pack_spec.md); có design hiện tại thì ghi $D/.studio/rea_request.md
  ref.py rea-status [--json]  REA đã cài chưa: installed | missing | unknown (cấu hình: references/rea.yaml)

Thứ tự tìm: biến môi trường IDLE_REF -> design/.ref trong thư mục hiện tại -> không dùng.
"""
import argparse
import os
import sys
import zipfile

import yaml

MANIFEST = "ref.yaml"


def _find_root(path):
    """Thư mục chứa ref.yaml: chính path hoặc một cấp con duy nhất (zip thường có thư mục bọc)."""
    if os.path.isfile(os.path.join(path, MANIFEST)):
        return path
    subs = [os.path.join(path, x) for x in os.listdir(path) if os.path.isdir(os.path.join(path, x))]
    hits = [s for s in subs if os.path.isfile(os.path.join(s, MANIFEST))]
    return hits[0] if len(hits) == 1 else None


def open_pack(path):
    """Trả về thư mục gốc bộ tham chiếu (giải nén zip nếu cần) hoặc None."""
    path = os.path.abspath(os.path.expanduser(path))
    if path.lower().endswith(".zip"):
        if not os.path.isfile(path):
            return None
        out = path[:-4]
        if not os.path.isdir(out):
            with zipfile.ZipFile(path) as z:
                z.extractall(out)
        path = out
    if not os.path.isdir(path):
        return None
    return _find_root(path)


def resolve_ref(repo="."):
    env = os.environ.get("IDLE_REF")
    if env:
        return None if env.strip().lower() == "none" else open_pack(env)
    p = os.path.join(repo, "design", ".ref")
    if os.path.isfile(p):
        val = open(p, encoding="utf-8").read().strip()
        if val and val.lower() != "none":
            return open_pack(val)
    return None


def load_manifest(root):
    if not root:
        return {}
    m = yaml.safe_load(open(os.path.join(root, MANIFEST), encoding="utf-8")) or {}
    m["_root"] = root
    return m


PLUGIN = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def genres():
    return yaml.safe_load(open(os.path.join(PLUGIN, "references", "genres.yaml"), encoding="utf-8"))


def pack_genres(m):
    """Danh sách kiểu game của bộ (thiếu = defense_shooter)."""
    g = m.get("genre", "defense_shooter")
    return g if isinstance(g, list) else [g]


def starter_root(genre=None):
    """Thư mục bộ khởi đầu của kiểu game (starter/<genre>/), None nếu kiểu đó không cần (model có sẵn công thức)."""
    gs = genres()
    rel = (gs["genres"].get(genre or gs["default"]) or {}).get("starter")
    p = os.path.join(PLUGIN, rel) if rel else None
    return p if p and os.path.isfile(os.path.join(p, MANIFEST)) else None


def effective_manifest(m, genre=None):
    """Bộ mà simulator dùng cho model: bộ của người dùng nếu cùng kiểu game, không thì bộ khởi đầu của kiểu
    (rules.md §1.6: bộ khác kiểu chỉ để tham khảo). Trả về {} nếu không có gì."""
    genre = genre or genres()["default"]
    if m and genre in pack_genres(m):
        return m
    st = load_manifest(starter_root(genre))
    if st:
        st["_starter"] = True
        if m:
            st["_reference_only"] = m.get("name", m["_root"])
    return st


def ref_get(m, dotted):
    """Đường dẫn tuyệt đối của một mục trong bản kê, None nếu không có."""
    cur = m
    for k in dotted.split("."):
        if not isinstance(cur, dict) or k not in cur:
            return None
        cur = cur[k]
    if isinstance(cur, str):
        p = os.path.join(m["_root"], cur)
        return p if os.path.exists(p) else None
    return cur


def rea_config():
    """Khối `rea:` của references/rea.yaml (chỗ cấu hình duy nhất về REA)."""
    p = os.path.join(PLUGIN, "references", "rea.yaml")
    return (yaml.safe_load(open(p, encoding="utf-8")) or {}).get("rea") or {}


def _slug(text):
    import re
    import unicodedata
    t = unicodedata.normalize("NFKD", text.replace("đ", "d").replace("Đ", "D"))
    t = "".join(c for c in t if not unicodedata.combining(c)).lower()
    return re.sub(r"[^a-z0-9]+", "-", t).strip("-") or "game"


def _current_design(repo="."):
    """$D nếu repo có design/.current (như studio_state.resolve_design), không thì None."""
    cur = os.path.join(repo, "design", ".current")
    if not os.path.isfile(cur):
        return None
    slug = open(cur, encoding="utf-8").read().strip()
    d = os.path.join(repo, "design", slug)
    return os.path.abspath(d) if slug and os.path.isdir(d) else None


def rea_request_text(game, genre, apk=None, out=None):
    """Nội dung REA_REQUEST.md đã điền."""
    gs = genres()["genres"]
    if genre not in gs:
        raise ValueError(f"kiểu game {genre!r} không có trong references/genres.yaml; có: {list(gs)}")
    cfg = rea_config()
    out = out or os.path.join("~", "idle-ref-packs", _slug(game))
    vals = {"game": game, "genre": genre, "apk_path": apk or "<đường dẫn APK: người dùng điền>",
            "out_dir": out, "plugin": PLUGIN, "sim_model": gs[genre].get("sim_model", ""),
            "rea_skill": cfg.get("skill") or cfg.get("plugin", "rea"), "rea_mcp": cfg.get("mcp_server") or "-",
            "rea_install": cfg.get("install", ""), "rea_doctor": cfg.get("doctor") or "-"}
    text = open(os.path.join(PLUGIN, "templates", "ref_pack", "REA_REQUEST.md"), encoding="utf-8").read()
    for k, v in vals.items():
        text = text.replace("{" + k + "}", str(v))
    return text


def rea_status(home=None):
    """(installed|missing|unknown, chi tiết). installed: ~/.claude.json có mcpServers.<mcp_server> (gốc hoặc trong
    projects) hoặc có ~/.claude/skills/<skill>; missing: không có cả hai; unknown: không đọc được cấu hình."""
    import json
    cfg = rea_config()
    home = home or os.path.expanduser("~")
    mcp, skill = cfg.get("mcp_server") or cfg.get("plugin", "rea"), cfg.get("skill")
    found, unreadable = [], []
    if skill and os.path.isdir(os.path.join(home, ".claude", "skills", skill)):
        found.append(f"skill ~/.claude/skills/{skill}")
    cj = os.path.join(home, ".claude.json")
    if os.path.exists(cj):
        try:
            data = json.load(open(cj, encoding="utf-8")) or {}
            blocks = [data.get("mcpServers") or {}] + [(p or {}).get("mcpServers") or {}
                                                       for p in (data.get("projects") or {}).values()
                                                       if isinstance(p, dict)]
            if any(isinstance(b, dict) and mcp in b for b in blocks):
                found.append(f"mcpServers.{mcp} trong ~/.claude.json")
        except (OSError, ValueError, AttributeError) as e:
            unreadable.append(f"~/.claude.json: {e}")
    if found:
        return "installed", found
    if unreadable:
        return "unknown", unreadable
    return "missing", []


def main():
    if sys.argv[1:2] == ["check"]:
        import ref_check
        sys.argv = [sys.argv[0]] + sys.argv[2:]
        return ref_check.main()
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("path")
    sub.add_parser("show")
    x = sub.add_parser("set"); x.add_argument("path"); x.add_argument("--repo", default=".")
    x = sub.add_parser("none"); x.add_argument("--repo", default=".")
    x = sub.add_parser("get"); x.add_argument("key")
    x = sub.add_parser("note"); x.add_argument("skill")
    x = sub.add_parser("starter"); x.add_argument("--genre")
    x = sub.add_parser("rea-request"); x.add_argument("--game", required=True); x.add_argument("--genre")
    x.add_argument("--apk"); x.add_argument("--out"); x.add_argument("--repo", default=".")
    x.add_argument("--stdout", action="store_true", help="in ra thay vì ghi vào $D/.studio/rea_request.md")
    x = sub.add_parser("rea-status"); x.add_argument("--json", action="store_true"); x.add_argument("--home")
    a = ap.parse_args()

    if a.cmd == "rea-status":
        st, info = rea_status(a.home)
        if a.json:
            import json
            print(json.dumps({"status": st, "detail": info, "install": rea_config().get("install", "")},
                             ensure_ascii=False))
        else:
            print(st)
            for i in info:
                print("  " + i, file=sys.stderr)
            if st != "installed":
                print("  cài: " + rea_config().get("install", ""), file=sys.stderr)
        return

    if a.cmd == "rea-request":
        try:
            text = rea_request_text(a.game, a.genre or genres()["default"], a.apk, a.out)
        except ValueError as e:
            sys.exit(str(e))
        install = rea_config().get("install", "")
        d = None if a.stdout else _current_design(a.repo)
        if d:
            p = os.path.join(d, ".studio", "rea_request.md")
            os.makedirs(os.path.dirname(p), exist_ok=True)
            with open(p, "w", encoding="utf-8") as f:
                f.write(text)
            print(p)
        else:
            print(text)
        print("Cài REA nếu chưa có: " + install, file=sys.stderr)
        return

    if a.cmd in ("set", "none"):
        os.makedirs(os.path.join(a.repo, "design"), exist_ok=True)
        val = "none"
        if a.cmd == "set":
            root = open_pack(a.path)
            if not root:
                sys.exit(f"Không thấy {MANIFEST} trong {a.path}")
            val = root
            import ref_check
            rep, _ = ref_check.check(root)
            for r in rep.errors:
                print(f"ERR  {r['what']}: {r['detail']}", file=sys.stderr)
            if rep.errors:
                print("Bộ có lỗi; chạy `ref.py check` để xem đủ.", file=sys.stderr)
        with open(os.path.join(a.repo, "design", ".ref"), "w", encoding="utf-8") as f:
            f.write(val + "\n")
        print(val)
        return

    if a.cmd == "starter":
        p = starter_root(a.genre)
        if not p:
            sys.exit(1)
        print(p)
        return

    root = resolve_ref()
    m = load_manifest(root)
    if a.cmd == "path":
        print(root or "")
    elif a.cmd == "show":
        if not root:
            print("Không dùng bộ tham chiếu.")
            return
        print(f"{m.get('name', '?')}  ({root})")
        print(m.get("description", ""))
        print("genre:", m.get("genre", "defense_shooter (mặc định)"))
        notes = ref_get(m, "notes_dir")
        if notes:
            print("skill_notes:", ", ".join(sorted(f[:-3] for f in os.listdir(notes) if f.endswith(".md"))))
        for k in ("rules", "handbook", "prompt_template", "glossary_seed", "model.rules_ref", "model.sim_config"):
            print(f"  {k}: {ref_get(m, k) or '-'}")
        for k, v in (m.get("tables") or {}).items():
            print(f"  tables.{k}: {ref_get(m, 'tables.' + k) or '-'}")
    elif a.cmd == "get":
        v = ref_get(m, a.key) if root else None
        if v is None:
            sys.exit(1)
        print(v)
    elif a.cmd == "note":
        notes = ref_get(m, "notes_dir") if root else None
        p = os.path.join(notes, a.skill + ".md") if notes else None
        if not p or not os.path.isfile(p):
            sys.exit(1)
        print(p)


if __name__ == "__main__":
    main()
