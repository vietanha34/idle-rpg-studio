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
    a = ap.parse_args()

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
