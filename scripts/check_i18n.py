#!/usr/bin/env python3
"""Kiểm hai bản ngôn ngữ của bộ câu hỏi phỏng vấn có cùng cấu trúc.

    python3 scripts/check_i18n.py [interview.yaml] [interview.en.yaml]

So: id và thứ tự vòng, field và thứ tự câu, khóa của từng câu, các khóa không dịch
(field, group, depth, used_by, multi, studio, always_ask), số lựa chọn, `default` và `follow_up.when` (một giá trị hoặc danh sách)
trỏ cùng vị trí lựa chọn, khóa `option_desc`, độ dài `catalog`. Lệch thì in danh sách và thoát 1.
"""
import os
import sys

import yaml

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEFAULT_BASE = os.path.join(ROOT, "references", "interview.yaml")
DEFAULT_OTHER = os.path.join(ROOT, "references", "interview.en.yaml")

SAME_KEYS = ("field", "group", "depth", "used_by", "multi", "studio", "always_ask")
KEYWORDS = ("free", "suggest", "ask")


def _opt_index(options, value):
    if isinstance(options, list):
        for i, o in enumerate(options):
            if o == value:
                return i
    return None


def _check_value(path, key, a, b, a_opts, b_opts, errs):
    """`default` hoặc `when`: cùng từ khoá, hoặc trỏ cùng vị trí trong options."""
    if isinstance(a, list) or isinstance(b, list):
        if not (isinstance(a, list) and isinstance(b, list)) or len(a) != len(b):
            errs.append(f"{path}: {key} khác dạng hoặc độ dài ({a!r} / {b!r})")
            return
        for i, (x, y) in enumerate(zip(a, b)):
            _check_value(path, f"{key}[{i}]", x, y, a_opts, b_opts, errs)
        return
    if a in KEYWORDS or b in KEYWORDS or a == "*" or b == "*" or not isinstance(a, str) or not isinstance(b, str):
        if a != b:
            errs.append(f"{path}: {key} phải giống nhau ({a!r} / {b!r})")
        return
    ia, ib = _opt_index(a_opts, a), _opt_index(b_opts, b)
    if ia is None and ib is None:
        return  # giá trị tự do (không nằm trong options), không so được vị trí
    if ia != ib:
        errs.append(f"{path}: {key} trỏ lựa chọn khác vị trí ({a!r} ở {ia} / {b!r} ở {ib})")


def _check_question(path, a, b, parent_a, parent_b, errs):
    if set(a) != set(b):
        errs.append(f"{path}: khóa khác nhau: chỉ ở bản gốc {sorted(set(a) - set(b))}, "
                    f"chỉ ở bản dịch {sorted(set(b) - set(a))}")
    for k in SAME_KEYS:
        if a.get(k) != b.get(k):
            errs.append(f"{path}: {k} khác ({a.get(k)!r} / {b.get(k)!r})")
    ao, bo = a.get("options"), b.get("options")
    if isinstance(ao, list) and isinstance(bo, list):
        if len(ao) != len(bo):
            errs.append(f"{path}: số lựa chọn khác ({len(ao)} / {len(bo)})")
        else:
            for i, (x, y) in enumerate(zip(ao, bo)):
                if (not isinstance(x, str) or x in KEYWORDS or not isinstance(y, str) or y in KEYWORDS) and x != y:
                    errs.append(f"{path}: options[{i}] không dịch được phải giống nhau ({x!r} / {y!r})")
    elif ao != bo:
        errs.append(f"{path}: options khác dạng ({ao!r} / {bo!r})")
    if "default" in a and "default" in b:
        _check_value(path, "default", a["default"], b["default"], ao, bo, errs)
    if "when" in a and "when" in b:
        _check_value(path, "when", a["when"], b["when"], parent_a, parent_b, errs)
        for w, opts, side in ((a["when"], parent_a, "bản gốc"), (b["when"], parent_b, "bản dịch")):
            for x in (w if isinstance(w, list) else [w]):   # when là danh sách = khớp một trong các lựa chọn
                if x != "*" and _opt_index(opts, x) is None:
                    errs.append(f"{path}: when {x!r} không có trong options của câu cha ({side})")
    for side, q, opts in (("bản gốc", a, ao), ("bản dịch", b, bo)):
        for k in (q.get("option_desc") or {}):
            if _opt_index(opts, k) is None:
                errs.append(f"{path}: option_desc {k!r} không có trong options ({side})")
    da, db = a.get("option_desc") or {}, b.get("option_desc") or {}
    if [_opt_index(ao, k) for k in da] != [_opt_index(bo, k) for k in db]:
        errs.append(f"{path}: option_desc không trỏ cùng các lựa chọn")
    if len(a.get("catalog") or []) != len(b.get("catalog") or []):
        errs.append(f"{path}: catalog khác độ dài")
    fa, fb = a.get("follow_up") or [], b.get("follow_up") or []
    if len(fa) != len(fb):
        errs.append(f"{path}: số câu con khác ({len(fa)} / {len(fb)})")
    for i, (x, y) in enumerate(zip(fa, fb)):
        _check_question(f"{path}.follow_up[{i}]({x.get('field')})", x, y, ao, bo, errs)


def check(base_path, other_path):
    with open(base_path, encoding="utf-8") as f:
        base = yaml.safe_load(f)
    with open(other_path, encoding="utf-8") as f:
        other = yaml.safe_load(f)
    errs = []
    ra, rb = base.get("rounds") or [], other.get("rounds") or []
    ids_a, ids_b = [r.get("id") for r in ra], [r.get("id") for r in rb]
    if ids_a != ids_b:
        errs.append(f"id vòng khác: {ids_a} / {ids_b}")
    for a, b in zip(ra, rb):
        rid = a.get("id")
        if set(a) != set(b):
            errs.append(f"{rid}: khóa của vòng khác ({sorted(a)} / {sorted(b)})")
        qa, qb = a.get("questions") or [], b.get("questions") or []
        fa, fb = [q.get("field") for q in qa], [q.get("field") for q in qb]
        if fa != fb:
            errs.append(f"{rid}: danh sách câu khác: chỉ ở bản gốc {sorted(set(fa) - set(fb))}, "
                        f"chỉ ở bản dịch {sorted(set(fb) - set(fa))}" if set(fa) != set(fb)
                        else f"{rid}: thứ tự câu khác")
            continue
        for i, (x, y) in enumerate(zip(qa, qb)):
            _check_question(f"{rid}.{x.get('field')}", x, y, None, None, errs)
    return errs


def main(argv):
    base = argv[1] if len(argv) > 1 else DEFAULT_BASE
    other = argv[2] if len(argv) > 2 else DEFAULT_OTHER
    errs = check(base, other)
    if errs:
        print(f"ERR {len(errs)} chỗ lệch giữa {os.path.basename(base)} và {os.path.basename(other)}:")
        for e in errs:
            print("  - " + e)
        return 1
    print(f"OK {os.path.basename(base)} và {os.path.basename(other)} cùng cấu trúc")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
