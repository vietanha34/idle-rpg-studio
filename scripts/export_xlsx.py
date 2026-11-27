#!/usr/bin/env python3
"""Ghép CSV thành các workbook Excel trong $D/output/excel/ (chỉ để xem, không sửa tay).

  export_xlsx.py [--design D] [--book Arsenal] [--all-in-one]

Mỗi bảng trong templates/schemas.yaml có `xlsx: <Workbook>`; mỗi bảng là một sheet.
--all-in-one ghi thêm GameData.xlsx chứa mọi sheet. Sheet `_README` ghi nguồn và thời điểm xuất.
Dòng có _source bắt đầu bằng PROPOSED được tô vàng; cột _source tô xám.
"""
import argparse
import csv
import datetime as dt
import os
import sys

import yaml
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill
from openpyxl.utils import get_column_letter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from studio_state import resolve_design  # noqa: E402

YELLOW = PatternFill("solid", fgColor="FFF2CC")
GREY = PatternFill("solid", fgColor="EDEDED")
HEAD = PatternFill("solid", fgColor="DDEBF7")


def num(v):
    try:
        f = float(v)
        return int(f) if f.is_integer() and "." not in v and "e" not in v.lower() else f
    except (TypeError, ValueError):
        return v


def add_sheet(wb, name, path):
    with open(path, encoding="utf-8-sig", newline="") as f:
        rows = list(csv.reader(f))
    ws = wb.create_sheet(name[:31])
    if not rows:
        return ws
    head = rows[0]
    ws.append(head)
    for c in ws[1]:
        c.font, c.fill = Font(bold=True), HEAD
    src_i = head.index("_source") if "_source" in head else None
    for r in rows[1:]:
        ws.append([num(v) for v in r])
        if src_i is not None and src_i < len(r) and r[src_i].strip().upper().startswith("PROPOSED"):
            for c in ws[ws.max_row]:
                c.fill = YELLOW
    if src_i is not None:
        for row in ws.iter_rows(min_row=2, min_col=src_i + 1, max_col=src_i + 1):
            for c in row:
                if c.fill != YELLOW:
                    c.fill = GREY
    for i, h in enumerate(head, start=1):
        width = max([len(str(h))] + [len(str(r[i - 1])) for r in rows[1:200] if i - 1 < len(r)])
        ws.column_dimensions[get_column_letter(i)].width = min(60, max(8, width + 2))
    ws.freeze_panes = "A2"
    return ws


def readme(wb, slug, sheets):
    ws = wb.create_sheet("_README", 0)
    ws.append(["Game", slug])
    ws.append(["Xuất lúc", dt.datetime.now().isoformat(timespec="seconds")])
    ws.append(["Nguồn", "CSV trong design/<slug>/; sửa CSV hoặc dùng import_xlsx.py, không sửa file này rồi bỏ đó"])
    ws.append(["Tô vàng", "dòng PROPOSED, chờ duyệt"])
    ws.append([])
    ws.append(["Sheet"] + [])
    for s in sheets:
        ws.append([s])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--design")
    ap.add_argument("--book", nargs="*")
    ap.add_argument("--all-in-one", action="store_true")
    a = ap.parse_args()
    d = resolve_design(a.design)
    with open(os.path.join(ROOT, "templates", "schemas.yaml"), encoding="utf-8") as f:
        schemas = yaml.safe_load(f)
    slug = os.path.basename(d)
    books = {}
    for name, sch in schemas.items():
        p = os.path.join(d, sch.get("dir", "data"), name + ".csv")
        if os.path.exists(p):
            books.setdefault(sch.get("xlsx", "Misc"), []).append((name, p))
    os.makedirs(os.path.join(d, "output/excel"), exist_ok=True)
    written = []
    for book, tables in books.items():
        if a.book and book not in a.book:
            continue
        wb = Workbook(); wb.remove(wb.active)
        for name, p in tables:
            add_sheet(wb, name, p)
        readme(wb, slug, [n for n, _ in tables])
        out = os.path.join(d, "output/excel", f"{book}.xlsx")
        wb.save(out); written.append(out)
    if a.all_in_one:
        wb = Workbook(); wb.remove(wb.active)
        names = []
        for book in books:
            for name, p in books[book]:
                add_sheet(wb, name, p); names.append(name)
        readme(wb, slug, names)
        out = os.path.join(d, "output/excel", "GameData.xlsx")
        wb.save(out); written.append(out)
    for w in written:
        print("ghi", os.path.relpath(w, d))


if __name__ == "__main__":
    main()
