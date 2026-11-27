#!/usr/bin/env python3
"""Đọc ngược một workbook đã sửa tay về CSV, báo khác biệt trước khi ghi.

  import_xlsx.py path/to/Arsenal.xlsx [--design D]          chỉ in khác biệt
  import_xlsx.py path/to/Arsenal.xlsx [--design D] --write  ghi đè CSV tương ứng

Sheet nào trùng tên bảng trong schemas.yaml thì được đọc; sheet _README, _Curves, _Rates
(không có trong schema) và dòng "Σ Tổng" bị bỏ qua.
Sau khi ghi, chạy validate.py và `studio_state.py status` để thấy bước nào thành lỗi thời.
"""
import argparse
import csv
import os
import sys

import yaml
from openpyxl import load_workbook

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from studio_state import resolve_design  # noqa: E402

TOTAL_MARK = "Σ Tổng"   # trùng với export_xlsx.py: dòng công thức tổng, không nhập ngược


def norm(v):
    if v is None:
        return ""
    if isinstance(v, float) and v.is_integer():
        return str(int(v))
    return str(v)


def same(a, b):
    if a == b:
        return True
    try:
        return abs(float(a) - float(b)) <= 1e-12 * max(1.0, abs(float(a)))
    except ValueError:
        return False


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("xlsx")
    ap.add_argument("--design")
    ap.add_argument("--write", action="store_true")
    a = ap.parse_args()
    d = resolve_design(a.design)
    with open(os.path.join(ROOT, "templates", "schemas.yaml"), encoding="utf-8") as f:
        schemas = yaml.safe_load(f)
    wb = load_workbook(a.xlsx, data_only=True)
    total = 0
    for ws in wb.worksheets:
        if ws.title not in schemas:
            continue
        rows = [[norm(c) for c in r] for r in ws.iter_rows(values_only=True)]
        rows = [r for r in rows if not (r and r[0].startswith(TOTAL_MARK))]   # dòng tổng =SUM chỉ để kiểm
        while rows and not any(rows[-1]):
            rows.pop()
        p = os.path.join(d, schemas[ws.title].get("dir", "data"), ws.title + ".csv")
        old = []
        if os.path.exists(p):
            with open(p, encoding="utf-8-sig", newline="") as f:
                old = list(csv.reader(f))
        diffs = []
        for i in range(max(len(old), len(rows))):
            o = old[i] if i < len(old) else None
            n = rows[i] if i < len(rows) else None
            if o is None or n is None:
                diffs.append(f"  dòng {i + 1}: {'thêm' if o is None else 'xóa'} {n or o}")
                continue
            for j in range(max(len(o), len(n))):
                ov = o[j] if j < len(o) else ""
                nv = n[j] if j < len(n) else ""
                if not same(ov, nv):
                    col = rows[0][j] if j < len(rows[0]) else j
                    diffs.append(f"  dòng {i + 1} cột {col}: '{ov}' -> '{nv}'")
        if diffs:
            print(f"{ws.title}: {len(diffs)} khác biệt")
            print("\n".join(diffs[:200]))
            total += len(diffs)
            if a.write:
                with open(p, "w", encoding="utf-8", newline="") as f:
                    csv.writer(f).writerows(rows)
                print(f"  đã ghi {os.path.relpath(p, d)}")
    print(f"Tổng {total} khác biệt." + ("" if a.write or not total else " Chạy lại với --write để ghi."))


if __name__ == "__main__":
    main()
