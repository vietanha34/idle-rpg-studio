#!/usr/bin/env python3
"""Kiểm mọi bảng CSV của một game theo templates/schemas.yaml.

  validate.py [--design D] [--table Weapon ...] [--strict]

Kiểm: đủ cột, cột lạ, giá trị bắt buộc, kiểu, min/max, khóa trùng, khóa ngoại, tỉ lệ Gacha cộng 100,
_source không rỗng, PROPOSED được liệt kê trong decisions.md.
Mã thoát 1 nếu có lỗi chặn (ERROR). WARN không chặn trừ khi --strict.
"""
import argparse
import csv
import os
import sys

import yaml

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from studio_state import resolve_design  # noqa: E402


def load_schemas():
    with open(os.path.join(ROOT, "templates", "schemas.yaml"), encoding="utf-8") as f:
        return yaml.safe_load(f)


def table_path(d, name, sch):
    return os.path.join(d, sch.get("dir", "data"), name + ".csv")


def read_csv(p):
    with open(p, encoding="utf-8-sig", newline="") as f:
        r = csv.DictReader(f)
        return r.fieldnames or [], list(r)


def cast(v, t):
    if t == "int":
        f = float(v)
        if f != int(f):
            raise ValueError
        return int(f)
    if t == "float":
        return float(v)
    if t == "bool":
        if v.lower() not in ("true", "false", "0", "1"):
            raise ValueError
        return v.lower() in ("true", "1")
    return v


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--design")
    ap.add_argument("--table", nargs="*")
    ap.add_argument("--strict", action="store_true")
    a = ap.parse_args()
    d = resolve_design(a.design)
    schemas = load_schemas()
    issues = []  # (level, table, row, msg)
    data = {}

    present = {n: s for n, s in schemas.items() if os.path.exists(table_path(d, n, s))}
    known = {os.path.splitext(f)[0] for f in os.listdir(os.path.join(d, "data")) if f.endswith(".csv")} \
        if os.path.isdir(os.path.join(d, "data")) else set()
    for extra in sorted(known - set(schemas)):
        issues.append(("WARN", extra, "-", "bảng không có schema trong templates/schemas.yaml"))

    targets = a.table or list(present)
    for name in present:
        cols, rows = read_csv(table_path(d, name, present[name]))
        data[name] = (cols, rows)

    for name in targets:
        if name not in present:
            issues.append(("WARN", name, "-", "chưa có file"))
            continue
        sch = present[name]
        cols, rows = data[name]
        spec = sch["columns"]
        for c in spec:
            if c not in cols:
                lvl = "ERROR" if spec[c].get("required") else "WARN"
                issues.append((lvl, name, "-", f"thiếu cột {c}"))
        for c in cols:
            if c not in spec:
                issues.append(("WARN", name, "-", f"cột lạ {c} (thêm vào schema nếu chủ ý)"))
        seen = set()
        key = sch.get("key")
        for i, row in enumerate(rows, start=2):
            for c, cs in spec.items():
                v = (row.get(c) or "").strip()
                if not v:
                    if cs.get("required"):
                        issues.append(("ERROR", name, i, f"{c} rỗng"))
                    continue
                t = cs.get("type", "str")
                try:
                    x = cast(v, t)
                except ValueError:
                    issues.append(("ERROR", name, i, f"{c}='{v}' không phải {t}"))
                    continue
                if t in ("int", "float"):
                    if "min" in cs and x < cs["min"]:
                        issues.append(("ERROR", name, i, f"{c}={x} < min {cs['min']}"))
                    if "max" in cs and x > cs["max"]:
                        issues.append(("ERROR", name, i, f"{c}={x} > max {cs['max']}"))
                if cs.get("enum") and x not in cs["enum"]:
                    issues.append(("ERROR", name, i, f"{c}='{v}' không thuộc {'|'.join(map(str, cs['enum']))}"))
                fk = cs.get("fk")
                if fk:
                    ft, fc = fk.split(".")
                    if ft in data:
                        vals = {(r.get(fc) or "").strip() for r in data[ft][1]}
                        for part in (v.split(";") if t == "list" else [v]):
                            if part and part not in vals:
                                issues.append(("ERROR", name, i, f"{c}='{part}' không có trong {fk}"))
                    else:
                        issues.append(("WARN", name, i, f"không kiểm được {c}: chưa có bảng {ft}"))
            if key:
                k = (row.get(key) or "").strip()
                if k in seen:
                    issues.append(("ERROR", name, i, f"khóa {key}='{k}' trùng"))
                seen.add(k)
            src = (row.get("_source") or "").strip()
            if "_source" in spec and src.upper().startswith("PROPOSED"):
                issues.append(("INFO", name, i, f"PROPOSED: {src[:80]}"))
            if name == "Gacha" and row.get("rates"):
                try:
                    tot = sum(float(p.split(":")[1]) for p in row["rates"].split(";") if p)
                    if abs(tot - 100) > 1e-6:
                        issues.append(("ERROR", name, i, f"tỉ lệ cộng {tot}, phải 100"))
                except (IndexError, ValueError):
                    issues.append(("ERROR", name, i, "rates phải dạng 'grade:pct;grade:pct'"))

    proposed = [x for x in issues if x[0] == "INFO"]
    dec = os.path.join(d, "decisions.md")
    if proposed and os.path.exists(dec):
        text = open(dec, encoding="utf-8").read()
        if "PROPOSED" in text and text.count("\n|") <= 2:
            issues.append(("WARN", "decisions.md", "-", f"{len(proposed)} dòng PROPOSED nhưng bảng chờ duyệt đang trống"))

    order = {"ERROR": 0, "WARN": 1, "INFO": 2}
    issues.sort(key=lambda x: (order[x[0]], x[1], str(x[2])))
    for lvl, t, r, m in issues:
        print(f"{lvl:<5} {t}:{r}  {m}")
    n_err = sum(1 for x in issues if x[0] == "ERROR")
    n_warn = sum(1 for x in issues if x[0] == "WARN")
    print(f"\n{len(present)} bảng, {n_err} ERROR, {n_warn} WARN, {len(proposed)} PROPOSED")
    sys.exit(1 if n_err or (a.strict and n_warn) else 0)


if __name__ == "__main__":
    main()
