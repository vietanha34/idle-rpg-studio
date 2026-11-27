#!/usr/bin/env python3
"""Ghép CSV thành các workbook Excel trong $D/output/excel/ (chỉ để xem, không sửa tay).

  export_xlsx.py [--design D] [--book Arsenal] [--all-in-one]

Mỗi bảng trong templates/schemas.yaml có `xlsx: <Workbook>`; mỗi bảng là một sheet.
--all-in-one ghi thêm GameData.xlsx chứa mọi sheet. Sheet `_README` ghi nguồn, chú thích màu
và mục lục có liên kết tới từng sheet.

Định dạng: hàng tiêu đề cố định + bộ lọc; định dạng số theo kiểu cột trong schema; cột _source
tô xám; dòng PROPOSED tô vàng; cột có `fk` tới bảng cùng workbook có danh sách thả xuống.

Công thức sống (không ghi đè giá trị trong bảng):
- `_Curves`: chỉ khi có data/Define.csv. Mỗi hằng số Define là một ô có tên (defined name = key),
  để gõ công thức kiểu `=base_hp*growth^n`.
- `_Rates`: khi có bảng Gacha. Tách cột rates ra từng grade theo pool, dòng "Σ Tổng" cuối là
  `=SUM(...)` để thấy ngay pool nào không cộng 100.
Các sheet bắt đầu bằng `_` không thuộc schema nên import_xlsx.py bỏ qua.
"""
import argparse
import csv
import datetime as dt
import os
import re
import sys

import yaml
from openpyxl import Workbook
from openpyxl.formatting.rule import CellIsRule
from openpyxl.styles import Font, PatternFill
from openpyxl.utils import get_column_letter, quote_sheetname
from openpyxl.workbook.defined_name import DefinedName
from openpyxl.worksheet.datavalidation import DataValidation

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from studio_state import resolve_design  # noqa: E402

YELLOW = PatternFill("solid", fgColor="FFF2CC")
GREY = PatternFill("solid", fgColor="EDEDED")
HEAD = PatternFill("solid", fgColor="DDEBF7")
RED = PatternFill("solid", fgColor="F8CBAD")
TOTAL_MARK = "Σ Tổng"      # import_xlsx.py bỏ qua dòng có ô đầu là dấu này
BIG = 1e9
FMT_INT, FMT_FLOAT, FMT_SCI = "0", "0.00##", "0.00E+00"
DV_SPARE = 200             # số dòng trống dưới dữ liệu vẫn có danh sách thả xuống


def num(v):
    try:
        f = float(v)
        return int(f) if f.is_integer() and "." not in v and "e" not in v.lower() else f
    except (TypeError, ValueError):
        return v


def fmt_for(t, v):
    """Định dạng số theo kiểu schema; số lớn dùng dạng khoa học."""
    if not isinstance(v, (int, float)) or isinstance(v, bool) or t not in ("int", "float"):
        return None
    if abs(v) > BIG:
        return FMT_SCI
    return FMT_INT if t == "int" else FMT_FLOAT


def add_sheet(wb, name, path, sch=None):
    """Thêm một sheet từ CSV. Trả về thông tin cho bước sau (fk, mục lục)."""
    with open(path, encoding="utf-8-sig", newline="") as f:
        rows = list(csv.reader(f))
    ws = wb.create_sheet(name[:31])
    info = {"name": name, "ws": ws, "head": rows[0] if rows else [], "n": max(0, len(rows) - 1), "sch": sch or {}}
    if not rows:
        return info
    head = rows[0]
    spec = (sch or {}).get("columns", {})
    types = [spec.get(h, {}).get("type", "str") for h in head]
    ws.append(head)
    for c in ws[1]:
        c.font, c.fill = Font(bold=True), HEAD
    src_i = head.index("_source") if "_source" in head else None
    for r in rows[1:]:
        ws.append([num(v) for v in r])
        line = ws[ws.max_row]
        for j, c in enumerate(line):
            fm = fmt_for(types[j] if j < len(types) else "str", c.value)
            if fm:
                c.number_format = fm
        if src_i is not None and src_i < len(r) and r[src_i].strip().upper().startswith("PROPOSED"):
            for c in line:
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
    ws.auto_filter.ref = f"A1:{get_column_letter(len(head))}{max(1, ws.max_row)}"
    return info


def add_fk_dropdowns(infos):
    """Danh sách thả xuống cho cột enum và cột fk trỏ tới bảng có trong cùng workbook (bỏ qua cột kiểu list)."""
    by_name = {i["name"]: i for i in infos}
    for info in infos:
        spec = info["sch"].get("columns", {})
        for j, h in enumerate(info["head"], start=1):
            cs = spec.get(h, {})
            if cs.get("enum"):
                dv = DataValidation(type="list", formula1='"' + ",".join(map(str, cs["enum"])) + '"', allow_blank=True,
                                    errorStyle="warning", error="Giá trị không thuộc danh sách", errorTitle="Danh sách")
                letter = get_column_letter(j)
                dv.add(f"{letter}2:{letter}{info['n'] + 1 + DV_SPARE}")
                info["ws"].add_data_validation(dv)
                continue
            fk = cs.get("fk")
            if not fk or cs.get("type") == "list" or "." not in fk:
                continue
            ft, fc = fk.split(".", 1)
            tgt = by_name.get(ft)
            if not tgt or fc not in tgt["head"] or tgt["n"] == 0:
                continue
            col = get_column_letter(tgt["head"].index(fc) + 1)
            ref = f"{quote_sheetname(tgt['ws'].title)}!${col}$2:${col}${tgt['n'] + 1}"
            dv = DataValidation(type="list", formula1=f"={ref}", allow_blank=True, errorStyle="warning",
                                error=f"Giá trị không có trong {fk}", errorTitle="Khóa ngoại")
            letter = get_column_letter(j)
            dv.add(f"{letter}2:{letter}{info['n'] + 1 + DV_SPARE}")
            info["ws"].add_data_validation(dv)


def safe_name(key, used):
    """Đổi key Define thành defined name hợp lệ của Excel (không trùng địa chỉ ô, không trùng nhau)."""
    n = re.sub(r"[^A-Za-z0-9_.]", "_", key.strip()) or "_"
    if not re.match(r"[A-Za-z_]", n) or re.fullmatch(r"[A-Za-z]{1,3}\d+", n) \
            or re.fullmatch(r"[RrCc]\d*([RrCc]\d*)?", n) or n.upper() in ("TRUE", "FALSE"):
        n = "_" + n
    base, k = n, 2
    while n.lower() in used:
        n, k = f"{base}_{k}", k + 1
    used.add(n.lower())
    return n


def add_curves(wb, define_path, define_ws=None):
    """Sheet _Curves: mỗi hằng số Define là một ô có tên. Nếu workbook có sheet Define thì ô
    liên kết bằng công thức tới Define, sửa Define là _Curves đổi theo."""
    with open(define_path, encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    ws = wb.create_sheet("_Curves")
    ws.append(["key", "value", "tên trong công thức", "ghi chú"])
    for c in ws[1]:
        c.font, c.fill = Font(bold=True), HEAD
    link = {}
    if define_ws is not None:
        head = [c.value for c in define_ws[1]]
        if "key" in head and "value" in head:
            kc, vc = head.index("key") + 1, get_column_letter(head.index("value") + 1)
            for rr in range(2, define_ws.max_row + 1):
                k = define_ws.cell(rr, kc).value
                if k is not None:
                    link.setdefault(str(k).strip(), f"={quote_sheetname(define_ws.title)}!${vc}${rr}")
    used = set()
    for r in rows:
        key = (r.get("key") or "").strip()
        if not key:
            continue
        nm = safe_name(key, used)
        val = num((r.get("value") or "").strip())
        cell = link.get(key, val)
        ws.append([key, cell, nm, "" if nm == key else "key có ký tự không hợp lệ, đã đổi tên"])
        c = ws.cell(ws.max_row, 2)
        if isinstance(val, (int, float)):
            c.number_format = FMT_SCI if abs(val) > BIG else "General"
        wb.defined_names[nm] = DefinedName(nm, attr_text=f"{quote_sheetname(ws.title)}!$B${ws.max_row}")
    ws.append([])
    ws.append(["Gõ công thức bằng tên ở cột C, ví dụ =base_hp*growth^(A2-1). Sheet này không được nhập ngược về CSV."])
    ws.cell(ws.max_row, 1).font = Font(italic=True, color="808080")
    for col, w in zip("ABCD", (28, 16, 28, 40)):
        ws.column_dimensions[col].width = w
    ws.freeze_panes = "A2"
    return ws


def parse_rates(s):
    out = []
    for p in (s or "").split(";"):
        p = p.strip()
        if not p:
            continue
        g, pct = p.split(":", 1)
        out.append((g.strip(), float(pct)))
    return out


def add_rates(wb, gacha_path):
    """Sheet _Rates: dòng = grade, cột = pool; dòng Σ Tổng cuối là =SUM sống, tô đỏ nếu khác 100."""
    with open(gacha_path, encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    pools, grades = [], []
    for r in rows:
        try:
            rates = dict(parse_rates(r.get("rates")))
        except ValueError:
            continue           # rates sai dạng: validate.py sẽ báo, ở đây bỏ qua pool đó
        if not rates:
            continue
        pools.append(((r.get("pool") or "").strip(), rates))
        grades += [g for g in rates if g not in grades]
    if not pools:
        return None
    ws = wb.create_sheet("_Rates")
    ws.append(["grade"] + [p for p, _ in pools])
    for c in ws[1]:
        c.font, c.fill = Font(bold=True), HEAD
    for g in grades:
        ws.append([num(g)] + [rates.get(g) for _, rates in pools])
        for c in ws[ws.max_row][1:]:
            c.number_format = FMT_FLOAT
    last = ws.max_row
    ws.append([TOTAL_MARK] + [f"=SUM({get_column_letter(j)}2:{get_column_letter(j)}{last})"
                              for j in range(2, len(pools) + 2)])
    tot = ws.max_row
    for c in ws[tot]:
        c.font = Font(italic=True, bold=c.column == 1)
        if c.column > 1:
            c.number_format = FMT_FLOAT
    end = get_column_letter(len(pools) + 1)
    ws.conditional_formatting.add(f"B{tot}:{end}{tot}",
                                  CellIsRule(operator="notBetween", formula=["99.999999", "100.000001"], fill=RED))
    ws.append([])
    ws.append(["Tách từ cột rates của Gacha để xem tổng; sửa tỉ lệ ở sheet Gacha. Không nhập ngược về CSV."])
    ws.cell(ws.max_row, 1).font = Font(italic=True, color="808080")
    ws.column_dimensions["A"].width = 12
    for j in range(2, len(pools) + 2):
        ws.column_dimensions[get_column_letter(j)].width = max(10, len(pools[j - 2][0]) + 2)
    ws.freeze_panes = "B2"
    return ws


def readme(wb, slug, sheets, helpers=()):
    ws = wb.create_sheet("_README", 0)
    ws.append(["Game", slug])
    ws.append(["Xuất lúc", dt.datetime.now().isoformat(timespec="seconds")])
    ws.append(["Nguồn", "CSV trong design/<slug>/; sửa CSV hoặc dùng import_xlsx.py, không sửa file này rồi bỏ đó"])
    ws.append([])
    ws.append(["Chú thích"])
    ws.cell(ws.max_row, 1).font = Font(bold=True)
    legend = [(HEAD, "Tiêu đề", "hàng tiêu đề, có bộ lọc"),
              (YELLOW, "Tô vàng", "dòng PROPOSED, chờ duyệt"),
              (GREY, "Tô xám", "cột _source: nguồn của số liệu"),
              (None, "Thả xuống", "cột khóa ngoại tới bảng cùng workbook (cảnh báo, không chặn)"),
              (None, TOTAL_MARK, "dòng công thức =SUM in nghiêng, chỉ để kiểm, không nhập ngược"),
              (RED, "Tô đỏ", "tổng tỉ lệ khác 100")]
    for fill, k, v in legend:
        ws.append([k, v])
        if fill is not None:
            ws.cell(ws.max_row, 1).fill = fill
    ws.append([])
    ws.append(["Mục lục", "số dòng"])
    for c in ws[ws.max_row]:
        c.font = Font(bold=True)
    for title, n in list(sheets) + [(h, None) for h in helpers]:
        ws.append([title, n if n is not None else "phụ trợ"])
        c = ws.cell(ws.max_row, 1)
        c.hyperlink = f"#{quote_sheetname(title)}!A1"
        c.style = "Hyperlink"
    ws.column_dimensions["A"].width = 24
    ws.column_dimensions["B"].width = 70


def build(sheets, slug, define_path):
    """sheets: [(name, path, schema)]. Trả về Workbook đã đủ sheet phụ trợ."""
    wb = Workbook(); wb.remove(wb.active)
    infos = [add_sheet(wb, name, p, sch) for name, p, sch in sheets]
    add_fk_dropdowns(infos)
    helpers = []
    if define_path:
        define_ws = next((i["ws"] for i in infos if i["name"] == "Define" and i["n"]), None)
        helpers.append(add_curves(wb, define_path, define_ws).title)
    gacha = next((p for name, p, _ in sheets if name == "Gacha"), None)
    if gacha:
        ws = add_rates(wb, gacha)
        if ws is not None:
            helpers.append(ws.title)
    readme(wb, slug, [(i["ws"].title, i["n"]) for i in infos], helpers)
    return wb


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
            books.setdefault(sch.get("xlsx", "Misc"), []).append((name, p, sch))
    dp = os.path.join(d, schemas.get("Define", {}).get("dir", "data"), "Define.csv")
    define_path = dp if os.path.exists(dp) else None
    os.makedirs(os.path.join(d, "output/excel"), exist_ok=True)
    written = []
    for book, tables in books.items():
        if a.book and book not in a.book:
            continue
        out = os.path.join(d, "output/excel", f"{book}.xlsx")
        build(tables, slug, define_path).save(out); written.append(out)
    if a.all_in_one:
        out = os.path.join(d, "output/excel", "GameData.xlsx")
        build([t for book in books for t in books[book]], slug, define_path).save(out); written.append(out)
    for w in written:
        print("ghi", os.path.relpath(w, d))


if __name__ == "__main__":
    main()
