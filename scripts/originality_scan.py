#!/usr/bin/env python3
"""Quét thư mục thiết kế tìm tên, chữ, key asset của game tham chiếu.

  originality_scan.py [--design D] [--path FILE_OR_DIR ...]

ERROR (chặn): mục `originality` trong ref.yaml của bộ tham chiếu (banned_terms, banned_regex, giá trị các cột
label_columns trong bảng của data_dirs); mục banned_extra trong glossary.yaml.
WARN: thuật ngữ ở cột trái glossary (tên gốc của game tham chiếu) xuất hiện ngoài cột _source.
Bỏ qua: cột _source trong CSV, phần ghi nguồn (`nguồn: ...`, source_patterns), glossary.yaml, decisions.md,
.studio/, output/excel/, steps/10_sim/out/.
"""
import argparse
import csv
import os
import re
import sys

import yaml

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from studio_state import resolve_design  # noqa: E402
from ref import load_manifest, resolve_ref  # noqa: E402

SKIP_FILES = {"glossary.yaml", "decisions.md", "state.json", "README.md"}
SKIP_DIRS = {"output/excel", "steps/10_sim/out", ".studio", ".git"}
TEXT_EXT = {".md", ".csv", ".yaml", ".yml", ".json", ".txt", ".py", ".cs"}


def ref_rules():
    m = load_manifest(resolve_ref())
    o = m.get("originality") or {}
    regex = [re.compile(x) for x in o.get("banned_regex") or []]
    labels = set()
    cols = tuple(o.get("label_columns") or ())
    for sub in (m.get("data_dirs") or []) if cols else []:
        folder = os.path.join(m["_root"], sub)
        if not os.path.isdir(folder):
            continue
        for fn in os.listdir(folder):
            if not fn.endswith(".csv"):
                continue
            with open(os.path.join(folder, fn), encoding="utf-8-sig", newline="") as f:
                for row in csv.DictReader(f):
                    for c, v in row.items():
                        if c and c.startswith(cols) and v and len(v.strip()) >= 4 and not any(r.search(v) for r in regex):
                            labels.add(v.strip())
    src = "|".join(["_source[^\n]*", "nguồn:[^\n]*"] + list(o.get("source_patterns") or []))
    return list(o.get("banned_terms") or []), regex, labels, re.compile("(" + src + ")"), m.get("name")


def glossary_terms(d):
    p = os.path.join(d, "glossary.yaml")
    if not os.path.exists(p):
        return [], []
    g = yaml.safe_load(open(p, encoding="utf-8")) or {}
    terms = [t for t in (g.get("terms") or {}) if len(t) >= 3 and "(" not in t and "." not in t]
    return terms, g.get("banned_extra") or []


def iter_files(paths):
    for base in paths:
        if os.path.isfile(base):
            yield base
            continue
        for dp, dns, fns in os.walk(base):
            rel = os.path.relpath(dp, base)
            dns[:] = [x for x in dns if os.path.normpath(os.path.join(rel, x)) not in SKIP_DIRS and x not in SKIP_DIRS]
            for fn in fns:
                if fn in SKIP_FILES or os.path.splitext(fn)[1] not in TEXT_EXT:
                    continue
                yield os.path.join(dp, fn)


def lines_of(path, src_rx):
    if path.endswith(".csv"):
        with open(path, encoding="utf-8-sig", newline="") as f:
            r = csv.reader(f)
            head = next(r, [])
            yield 1, ",".join(h for h in head if h != "_source")
            for i, row in enumerate(r, start=2):
                yield i, ",".join(v for h, v in zip(head, row) if h != "_source")
    else:
        with open(path, encoding="utf-8", errors="replace") as f:
            for i, line in enumerate(f, start=1):
                yield i, src_rx.sub("", line)   # bỏ phần ghi nguồn


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--design")
    ap.add_argument("--path", nargs="*")
    a = ap.parse_args()
    d = resolve_design(a.design)
    brands, regex, labels, src_rx, ref_name = ref_rules()
    terms, banned = glossary_terms(d)
    errors = [re.compile(re.escape(x)) for x in brands + banned + sorted(labels, key=len, reverse=True)]
    if not ref_name:
        print("(không dùng bộ tham chiếu: chỉ quét banned_extra và thuật ngữ glossary)")
    warns = [re.compile(r"\b" + re.escape(t) + r"\b") for t in terms]
    n_err = n_warn = 0
    for path in iter_files(a.path or [d]):
        rel = os.path.relpath(path, d)
        for i, text in lines_of(path, src_rx):
            for rx in regex:
                if rx.search(text):
                    print(f"ERROR {rel}:{i} ký tự/mẫu bị cấm '{rx.pattern}'"); n_err += 1
            for rx in errors:
                if rx.search(text):
                    print(f"ERROR {rel}:{i} tên/key gốc '{rx.pattern.replace(chr(92), '')}'"); n_err += 1
            for rx in warns:
                if rx.search(text):
                    print(f"WARN  {rel}:{i} thuật ngữ gốc '{rx.pattern[2:-2].replace(chr(92), '')}' (dùng tên trong glossary)")
                    n_warn += 1
    print(f"\n{n_err} ERROR, {n_warn} WARN")
    sys.exit(1 if n_err else 0)


if __name__ == "__main__":
    main()
