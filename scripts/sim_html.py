#!/usr/bin/env python3
"""Báo cáo HTML một file cho kết quả simulator (skill 10).

Đọc thư mục --out của sim_core.py (summary.json, milestones.csv, stuck_points.csv, timeline_<hồ sơ>.csv) và ghi
một trang HTML tự chứa: CSS/JS nội tuyến, biểu đồ là SVG sinh bằng Python, không gọi mạng. Mở thẳng bằng trình duyệt
hoặc đăng làm Artifact cho cả nhóm. Không đọc log_*.csv (quá lớn, báo cáo không cần).

Chạy:  python3 sim_html.py <out_dir> [--title T] [--tolerance 20] [-o file.html]
Mặc định ghi <out_dir>/../sim_report.html.
"""
import argparse
import csv
import glob
import html
import json
import math
import os
import sys

PALETTE = 8  # số màu phân loại (--c1..--c8), hồ sơ thứ 9 trở đi quay vòng và đổi nét
DASHES = ["", "6 4", "2 3", "10 4 2 4"]

KIND_VI = {"stall": "vị trí đứng yên", "buy_gap": "khoảng mua giãn"}
FINAL_COLS = [("day", "Ngày"), ("play_min", "Phút chơi"), ("best_n", "Vị trí cao nhất"), ("n", "Vị trí hiện tại"),
              ("rebirths", "Số Rebirth"), ("rebirth_cur", "Tiền Rebirth"), ("units", "Đơn vị"),
              ("top_grade", "Bậc cao nhất"), ("draws", "Lượt rút"), ("merges", "Lượt gộp"), ("hard", "Tiền cứng"),
              ("overflow", "Tràn số")]


def esc(x):
    return html.escape("" if x is None else str(x), quote=True)


def num(x):
    """Chuỗi CSV -> float, trống/không phải số -> None."""
    if x is None or x == "":
        return None
    try:
        return float(x)
    except (TypeError, ValueError):
        return None


def fmt(x, nd=1):
    """Số kiểu Việt: 3.616,0 ; số rất lớn dạng 7,33e14."""
    v = num(x) if not isinstance(x, (int, float)) else float(x)
    if v is None:
        return esc(x) if x not in (None, "") else "—"
    if abs(v) >= 1e9:
        m, e = f"{v:.2e}".split("e")
        return f"{m.replace('.', ',')}e{int(e)}"
    if v == int(v) and nd <= 1 and abs(v) >= 100:
        s = f"{int(v):,}"
    else:
        s = f"{v:,.{nd}f}"
    return s.replace(",", "\x00").replace(".", ",").replace("\x00", ".")


def fmt_min(m):
    """Phút chơi -> nhãn ngắn (giây / phút / giờ)."""
    if m is None:
        return "—"
    if m < 1:
        return f"{fmt(m * 60, 0)} s"
    if m < 60:
        return f"{fmt(m, 1)} ph"
    return f"{fmt(m / 60, 1)} giờ"


def read_csv(path):
    if not os.path.isfile(path):
        return []
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def load(out_dir):
    summary = {}
    p = os.path.join(out_dir, "summary.json")
    if os.path.isfile(p):
        with open(p, encoding="utf-8") as f:
            summary = json.load(f)
    profiles = [k for k in summary if k != "gate"]
    timelines = {}
    for path in sorted(glob.glob(os.path.join(out_dir, "timeline_*.csv"))):
        name = os.path.basename(path)[len("timeline_"):-len(".csv")]
        timelines[name] = read_csv(path)
        if name not in profiles:
            profiles.append(name)
    ms = read_csv(os.path.join(out_dir, "milestones.csv"))
    stuck = read_csv(os.path.join(out_dir, "stuck_points.csv"))
    for r in ms + stuck:
        if r.get("profile") and r["profile"] not in profiles:
            profiles.append(r["profile"])
    return summary, profiles, timelines, ms, stuck


# ---------- các khối HTML ----------

def gate_block(gate, tol):
    if not gate:
        return '<section class="gate"><p class="muted">Không có summary.json: chưa có kết quả cổng.</p></section>'
    ok = bool(gate.get("pass"))
    badge = f'<span class="pill {"pass" if ok else "fail"}">{"QUA CỔNG" if ok else "KHÔNG QUA CỔNG"}</span>'
    items = []
    off = gate.get("off_target") or []
    if off:
        li = "".join(f"<li><b>{esc(p)}</b> · {esc(m)} · lệch {fmt(d)}%</li>" for p, m, d in off)
        items.append(f'<div class="gi bad"><h3>Lệch mục tiêu quá ±{fmt(tol, 0)}% ({len(off)})</h3><ul>{li}</ul></div>')
    else:
        items.append(f'<div class="gi"><h3>Lệch mục tiêu quá ±{fmt(tol, 0)}%</h3><p>Không có</p></div>')
    nr = gate.get("not_reached") or []
    if nr:
        li = "".join(f"<li><b>{esc(p)}</b> · {esc(m)}</li>" for p, m in nr)
        items.append(f'<div class="gi bad"><h3>Mốc chưa đạt ({len(nr)})</h3><ul>{li}</ul></div>')
    else:
        items.append('<div class="gi"><h3>Mốc chưa đạt</h3><p>Không có</p></div>')
    ov = gate.get("overflow_profiles") or []
    items.append(f'<div class="gi{" bad" if ov else ""}"><h3>Hồ sơ tràn số</h3>'
                 f'<p>{", ".join(f"<b>{esc(p)}</b>" for p in ov) if ov else "Không có"}</p></div>')
    items.append(f'<div class="gi"><h3>Điểm kẹt</h3><p><b>{esc(gate.get("stuck_points", 0))}</b> điểm '
                 f'(<a href="#stuck">xem bảng</a>)</p></div>')
    return (f'<section class="gate {"ok" if ok else "ko"}"><div class="gate-head">{badge}'
            f'<span class="muted">summary.json · gate.pass = {esc(str(ok).lower())}</span></div>'
            f'<div class="gate-grid">{"".join(items)}</div></section>')


def milestone_block(profiles, ms, tol):
    if not ms:
        return '<p class="muted">milestones.csv trống.</p>'
    cell, target, order = {}, {}, {}
    for r in ms:
        m, p = r.get("milestone", ""), r.get("profile", "")
        cell[(m, p)] = r
        t = num(r.get("target_min"))
        if t is not None:
            target[m] = t
        v = num(r.get("play_min"))
        if v is not None:
            order.setdefault(m, []).append(v)
    mss = sorted(order.keys() | {r.get("milestone", "") for r in ms},
                 key=lambda m: (sorted(order.get(m, [math.inf]))[len(order.get(m, [0])) // 2], m))
    head = "".join(f'<th scope="col"><span class="sw s{i % PALETTE + 1}"></span>{esc(p)}</th>'
                   for i, p in enumerate(profiles))
    rows = []
    for m in mss:
        tds = []
        for p in profiles:
            r = cell.get((m, p))
            if not r:
                cls = ' class="bad"' if m in target else ""
                tds.append(f'<td{cls}><span class="muted">chưa đạt</span></td>')
                continue
            v = num(r.get("play_min"))
            dev = num(r.get("deviation_pct"))
            extra = ""
            if dev is not None:
                bad = abs(dev) > tol
                extra = f'<span class="dev {"bad" if bad else "ok"}">{"+" if dev > 0 else ""}{fmt(dev)}%</span>'
            tip = f'ngày {esc(r.get("day"))}, phiên {esc(r.get("session"))}, {fmt_min(v)}'
            tds.append(f'<td title="{tip}"><span class="v">{fmt(v, 2) if v is not None and v < 10 else fmt(v)}</span>'
                       f'{extra}</td>')
        t = target.get(m)
        rows.append(f'<tr><th scope="row">{esc(m)}</th><td class="tgt">{fmt(t, 2) if t is not None else "—"}</td>'
                    f'{"".join(tds)}</tr>')
    return (f'<div class="tw"><table class="num"><thead><tr><th scope="col">Mốc</th><th scope="col">Mục tiêu</th>'
            f'{head}</tr></thead><tbody>{"".join(rows)}</tbody></table></div>')


def chart_block(profiles, timelines, stuck):
    series = []
    for i, p in enumerate(profiles):
        pts = [(num(r.get("play_min")), num(r.get("best_n"))) for r in timelines.get(p, [])]
        pts = [(x, y) for x, y in pts if x is not None and y is not None and x > 0]
        if pts:
            series.append((i, p, pts))
    if not series:
        return '<p class="muted">Không có timeline_*.csv để vẽ.</p>'
    xs = [x for _, _, pts in series for x, _ in pts]
    ys = [y for _, _, pts in series for _, y in pts]
    x0, x1 = math.log10(min(xs)), math.log10(max(xs))
    if x1 - x0 < 1e-9:
        x0, x1 = x0 - 0.5, x1 + 0.5
    ymax = max(ys) or 1
    step = 10 ** math.floor(math.log10(ymax))
    for k in (1, 2, 2.5, 5, 10):
        if ymax / (step * k) <= 6:
            step *= k
            break
    ytop = math.ceil(ymax / step) * step
    stuck_by = {}
    for r in stuck:
        x, yv = num(r.get("play_min")), num(r.get("best_n"))
        if x and yv is not None:
            stuck_by.setdefault(r.get("profile", ""), []).append((x, yv))
    wide = [(1, "1 ph"), (2, "2 ph"), (5, "5 ph"), (10, "10 ph"), (30, "30 ph"), (60, "1 giờ"), (120, "2 giờ"),
            (300, "5 giờ"), (600, "10 giờ"), (1200, "20 giờ"), (3000, "50 giờ"), (6000, "100 giờ"), (12000, "200 giờ")]
    narrow = [(1, "1ph"), (5, "5ph"), (30, "30ph"), (120, "2g"), (600, "10g"), (3000, "50g"), (12000, "200g")]

    def svg(W, H, L, B, ticks, cls):
        """Một bản SVG; bản rộng cho màn lớn, bản hẹp cho điện thoại (chữ không bị thu nhỏ quá)."""
        R, T = 14, 12
        sx = lambda x: L + (math.log10(x) - x0) / (x1 - x0) * (W - L - R)
        sy = lambda y: T + (1 - y / ytop) * (H - T - B)
        g = []
        for m, lab in ticks:  # lưới dọc: mốc thời gian dễ đọc
            if x0 - 1e-9 <= math.log10(m) <= x1 + 1e-9:
                X = sx(m)
                g.append(f'<line class="grid" x1="{X:.1f}" y1="{T}" x2="{X:.1f}" y2="{H - B}"/>'
                         f'<text class="tick" x="{X:.1f}" y="{H - B + 17}" text-anchor="middle">{lab}</text>')
        y = 0
        while y <= ytop + 1e-9:
            Y = sy(y)
            g.append(f'<line class="grid" x1="{L}" y1="{Y:.1f}" x2="{W - R}" y2="{Y:.1f}"/>'
                     f'<text class="tick" x="{L - 6}" y="{Y + 4:.1f}" text-anchor="end">{fmt(y, 0)}</text>')
            y += step
        g.append(f'<line class="axis" x1="{L}" y1="{H - B}" x2="{W - R}" y2="{H - B}"/>')
        g.append(f'<text class="lab" x="{(L + W - R) / 2:.0f}" y="{H - 5}" text-anchor="middle">'
                 f'phút chơi tích cực (thang log)</text>')
        for i, p, pts in series:
            dash = DASHES[(i // PALETTE) % len(DASHES)]
            d = " ".join(f"{sx(x):.1f},{sy(yv):.1f}" for x, yv in pts)
            marks = "".join(f'<circle class="mk" cx="{sx(x):.1f}" cy="{sy(yv):.1f}" r="3"/>'
                            for x, yv in stuck_by.get(p, []) if x > 0)
            lx, ly = pts[-1]
            g.append(f'<g class="ser s{i % PALETTE + 1}" data-p="{esc(p)}"><title>{esc(p)}</title>'
                     f'<polyline points="{d}"{f" stroke-dasharray={chr(34)}{dash}{chr(34)}" if dash else ""}/>'
                     f'{marks}<circle class="end" cx="{sx(lx):.1f}" cy="{sy(ly):.1f}" r="3.5"/></g>')
        return (f'<svg class="{cls}" viewBox="0 0 {W} {H}" role="img" '
                f'aria-label="Vị trí cao nhất theo phút chơi, mỗi đường một hồ sơ">{"".join(g)}</svg>')

    legend = "".join(f'<button type="button" class="lg" data-p="{esc(p)}" aria-pressed="true">'
                     f'<span class="sw s{i % PALETTE + 1}"></span>{esc(p)}</button>' for i, p, _ in series)
    return (f'<div class="legend" role="group" aria-label="Chú giải hồ sơ">{legend}'
            f'<span class="lg-note"><span class="ring"></span>điểm kẹt</span></div>'
            f'<figure class="chart">{svg(860, 380, 52, 42, wide, "wide")}{svg(340, 300, 40, 38, narrow, "narrow")}'
            f'<figcaption>Trục dọc: vị trí cao nhất (best_n). Bấm tên hồ sơ để làm mờ/hiện đường.</figcaption></figure>')


def final_block(profiles, summary, timelines, ms):
    first_rb = {r.get("profile"): num(r.get("play_min")) for r in ms if r.get("milestone") == "first_rebirth"}
    head = "".join(f'<th scope="col">{esc(lab)}</th>' for _, lab in FINAL_COLS)
    rows = []
    for i, p in enumerate(profiles):
        tl = timelines.get(p) or []
        last = tl[-1] if tl else (summary.get(p) or {}).get("final") or {}
        if not last:
            continue
        tds = []
        for k, _ in FINAL_COLS:
            v = last.get(k)
            if k == "overflow":
                bad = bool(num(v))
                tds.append(f'<td class="{"bad" if bad else ""}">{"có" if bad else "không"}</td>')
            elif k == "play_min":
                tds.append(f'<td title="{fmt_min(num(v))}">{fmt(v)}</td>')
            else:
                tds.append(f"<td>{fmt(v, 0) if k != 'rebirth_cur' else fmt(v)}</td>")
        rows.append(f'<tr><th scope="row"><span class="sw s{i % PALETTE + 1}"></span>{esc(p)}</th>{"".join(tds)}'
                    f'<td>{fmt_min(first_rb.get(p))}</td></tr>')
    if not rows:
        return '<p class="muted">Không có trạng thái cuối.</p>'
    return (f'<div class="tw"><table class="num"><thead><tr><th scope="col">Hồ sơ</th>{head}'
            f'<th scope="col">Rebirth đầu</th></tr></thead><tbody>{"".join(rows)}</tbody></table></div>')


def stuck_block(profiles, stuck):
    if not stuck:
        return '<p>Không có điểm kẹt.</p>'
    by = {}
    for r in stuck:
        by.setdefault(r.get("profile", ""), []).append(r)
    counts = "".join(f'<li><span class="sw s{profiles.index(p) % PALETTE + 1 if p in profiles else 1}"></span>'
                     f'<b>{esc(p)}</b> {len(by[p])}</li>' for p in profiles if p in by)
    parts = [f'<ul class="counts">{counts}</ul>']
    for p in [p for p in profiles if p in by]:
        rs = by[p]
        kinds = {}
        for r in rs:
            kinds[r.get("kind", "")] = kinds.get(r.get("kind", ""), 0) + 1
        ks = ", ".join(f"{esc(KIND_VI.get(k, k))}: {n}" for k, n in kinds.items())
        trs = "".join(
            f'<tr><td>{esc(KIND_VI.get(r.get("kind"), r.get("kind")))}</td><td>{esc(r.get("day") or "—")}</td>'
            f'<td>{fmt(r.get("play_min")) if r.get("play_min") else (fmt(r.get("play_hour"), 0) + " giờ" if r.get("play_hour") else "—")}</td>'
            f'<td>{fmt(r.get("best_n"), 0) if r.get("best_n") else "—"}</td><td class="txt">{esc(r.get("detail"))}</td></tr>'
            for r in rs)
        parts.append(f'<details><summary><b>{esc(p)}</b> · {len(rs)} điểm <span class="muted">({ks})</span></summary>'
                     f'<div class="tw"><table class="num"><thead><tr><th>Loại</th><th>Ngày</th><th>Phút chơi</th>'
                     f'<th>Vị trí cao nhất</th><th class="txt">Chi tiết</th></tr></thead><tbody>{trs}</tbody></table>'
                     f'</div></details>')
    return "".join(parts)


CSS = """
:root{--bg:#f7f7f5;--surface:#ffffff;--text:#1c1c1a;--muted:#6b6b66;--line:#e3e2dd;--grid:#ecebe6;
--ok:#1f7a4d;--ok-bg:#e3f3ea;--bad:#b3261e;--bad-bg:#fbe7e5;
--c1:#2a62c9;--c2:#d9480f;--c3:#0f8a6e;--c4:#a3359b;--c5:#a87300;--c6:#5b5bd6;--c7:#c22e58;--c8:#4d6b2a;color-scheme:light}
@media (prefers-color-scheme:dark){:root:not([data-theme="light"]){--bg:#141413;--surface:#1e1e1c;--text:#ecebe6;
--muted:#a3a29c;--line:#34332f;--grid:#2a2926;--ok:#6fd39f;--ok-bg:#16342a;--bad:#ff8a80;--bad-bg:#3d1d1a;
--c1:#79a6ff;--c2:#ff9159;--c3:#45d1ad;--c4:#e78ae0;--c5:#f0c04a;--c6:#a9a9ff;--c7:#ff86a8;--c8:#a6cf72;color-scheme:dark}}
:root[data-theme="dark"]{--bg:#141413;--surface:#1e1e1c;--text:#ecebe6;--muted:#a3a29c;--line:#34332f;--grid:#2a2926;
--ok:#6fd39f;--ok-bg:#16342a;--bad:#ff8a80;--bad-bg:#3d1d1a;--c1:#79a6ff;--c2:#ff9159;--c3:#45d1ad;--c4:#e78ae0;
--c5:#f0c04a;--c6:#a9a9ff;--c7:#ff86a8;--c8:#a6cf72;color-scheme:dark}
*{box-sizing:border-box}
html{-webkit-text-size-adjust:100%}
body{margin:0;background:var(--bg);color:var(--text);font:15px/1.5 system-ui,-apple-system,"Segoe UI",Roboto,sans-serif;
overflow-x:hidden}
main{max-width:1120px;margin:0 auto;padding:24px 16px 48px}
h1{font-size:1.6rem;line-height:1.25;margin:0 0 4px}
h2{font-size:1.15rem;margin:32px 0 10px}
h3{font-size:.85rem;margin:0 0 4px;color:var(--muted);font-weight:600}
a{color:var(--c1)}
.muted{color:var(--muted)}
.sub{margin:0 0 16px;color:var(--muted)}
section,.card{background:var(--surface);border:1px solid var(--line);border-radius:10px;padding:14px 16px}
.gate.ok{border-left:4px solid var(--ok)}.gate.ko{border-left:4px solid var(--bad)}
.gate-head{display:flex;flex-wrap:wrap;gap:8px 12px;align-items:center;margin-bottom:12px}
.pill{font-weight:700;letter-spacing:.02em;padding:4px 10px;border-radius:999px;font-size:.9rem}
.pill.pass{background:var(--ok-bg);color:var(--ok)}.pill.fail{background:var(--bad-bg);color:var(--bad)}
.gate-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(200px,1fr));gap:10px}
.gi{border:1px solid var(--line);border-radius:8px;padding:8px 10px;min-width:0}
.gi p,.gi ul{margin:0}.gi ul{padding-left:18px}.gi.bad{background:var(--bad-bg)}.gi.bad h3{color:var(--bad)}
.tw{overflow-x:auto;-webkit-overflow-scrolling:touch;border:1px solid var(--line);border-radius:10px;background:var(--surface);
max-width:100%}
table{border-collapse:collapse;width:100%;font-size:.9rem}
th,td{padding:6px 10px;border-bottom:1px solid var(--line);white-space:nowrap;text-align:right;vertical-align:top}
thead th{position:sticky;top:0;background:var(--surface);font-weight:600;color:var(--muted)}
th[scope=row],th:first-child,td:first-child{text-align:left}
tbody th{font-weight:600}
tbody tr:last-child>*{border-bottom:0}
table.num td{font-variant-numeric:tabular-nums}
td.txt,th.txt{text-align:left;white-space:normal;min-width:220px}
td.tgt{color:var(--muted)}
td.bad{background:var(--bad-bg);color:var(--bad)}
td .v{display:block}
.dev{display:inline-block;font-size:.78rem;padding:0 6px;border-radius:6px;margin-top:2px}
.dev.ok{color:var(--ok);background:var(--ok-bg)}.dev.bad{color:var(--bad);background:var(--bad-bg);font-weight:700}
.sw{display:inline-block;width:10px;height:10px;border-radius:2px;margin-right:6px;vertical-align:baseline}
.s1{color:var(--c1)}.s2{color:var(--c2)}.s3{color:var(--c3)}.s4{color:var(--c4)}.s5{color:var(--c5)}.s6{color:var(--c6)}
.s7{color:var(--c7)}.s8{color:var(--c8)}
.sw.s1{background:var(--c1)}.sw.s2{background:var(--c2)}.sw.s3{background:var(--c3)}.sw.s4{background:var(--c4)}
.sw.s5{background:var(--c5)}.sw.s6{background:var(--c6)}.sw.s7{background:var(--c7)}.sw.s8{background:var(--c8)}
.legend{display:flex;flex-wrap:wrap;gap:6px 8px;align-items:center;margin-bottom:8px}
.lg{font:inherit;font-size:.88rem;color:var(--text);background:var(--surface);border:1px solid var(--line);border-radius:999px;
padding:3px 10px;cursor:pointer;min-height:30px}
.lg[aria-pressed=false]{opacity:.45;text-decoration:line-through}
.lg-note{font-size:.85rem;color:var(--muted)}
.ring{display:inline-block;width:9px;height:9px;border:2px solid var(--muted);border-radius:50%;margin-right:5px;vertical-align:-1px}
figure.chart{margin:0;background:var(--surface);border:1px solid var(--line);border-radius:10px;padding:8px}
figure.chart svg{display:block;width:100%;height:auto;max-width:860px;margin:0 auto}
figure.chart svg.narrow{display:none}
figcaption{font-size:.82rem;color:var(--muted);padding:4px 6px 2px}
svg .grid{stroke:var(--grid);stroke-width:1}
svg .axis{stroke:var(--muted);stroke-width:1}
svg .tick,svg .lab{fill:var(--muted);font-size:12px;font-family:inherit}
svg .ser polyline{fill:none;stroke:currentColor;stroke-width:2.4;stroke-linejoin:round;stroke-linecap:round}
svg .ser .end{fill:currentColor}
svg .ser .mk{fill:var(--surface);stroke:currentColor;stroke-width:1.6}
svg .ser.dim{opacity:.12}
details{background:var(--surface);border:1px solid var(--line);border-radius:10px;margin:8px 0;padding:0}
details>summary{cursor:pointer;padding:10px 14px}
details .tw{border:0;border-top:1px solid var(--line);border-radius:0 0 10px 10px}
ul.counts{list-style:none;padding:0;margin:0 0 8px;display:flex;flex-wrap:wrap;gap:6px 16px}
.howto{line-height:1.6}.howto ul{margin:0;padding-left:20px}
footer{margin-top:28px;font-size:.8rem;color:var(--muted)}
@media (max-width:600px){figure.chart svg.wide{display:none}figure.chart svg.narrow{display:block}h1{font-size:1.3rem}th,td{padding:5px 8px}body{font-size:14px}}
"""

JS = """
document.querySelectorAll('.lg').forEach(function(b){b.addEventListener('click',function(){
var on=b.getAttribute('aria-pressed')!=='false';b.setAttribute('aria-pressed',on?'false':'true');
document.querySelectorAll('.ser').forEach(function(g){if(g.getAttribute('data-p')===b.getAttribute('data-p'))
g.classList.toggle('dim',on);});});});
"""


def build(out_dir, title="Báo cáo simulator", tol=20.0):
    summary, profiles, timelines, ms, stuck = load(out_dir)
    gate = summary.get("gate") or {}
    days = max((int(num(r.get("day")) or 0) for tl in timelines.values() for r in tl[-1:]), default=0)
    sub = f'{len(profiles)} hồ sơ · {days} ngày · nguồn: <code>{esc(os.path.basename(os.path.abspath(out_dir)))}/</code>'
    how = f"""<ul>
<li><b>Cổng</b> lấy nguyên từ <code>summary.json</code>: qua khi không mốc nào lệch mục tiêu quá ±{fmt(tol, 0)}% và mọi mốc
có mục tiêu đều đạt ở các hồ sơ kiểm mục tiêu. Lợi Rebirth lần 1 (≥ ×5) và duyệt của người dùng là hai điều kiện còn lại,
đo ở bước 4 của skill simulator.</li>
<li><b>Bảng mốc</b>: số là phút chơi tích cực khi đạt mốc (rê chuột để xem ngày/phiên). Nhãn % là độ lệch so với
mục tiêu, chỉ có ở hồ sơ kiểm mục tiêu; đỏ khi vượt ±{fmt(tol, 0)}%. Ô đỏ “chưa đạt” = mốc có mục tiêu mà hồ sơ không tới.</li>
<li><b>Biểu đồ</b>: trục ngang là thang log nên giai đoạn đầu được giãn ra. Đường nằm ngang lâu = tường; vòng tròn rỗng
là điểm kẹt (vị trí cao nhất đứng yên quá ngưỡng <code>stall_minutes</code>).</li>
<li><b>Điểm kẹt</b>: theo ngưỡng cảnh báo trong handbook (khoảng giữa hai lần mua tăng quá ×3 trong 1 giờ, hoặc vị trí
không tăng). Với mỗi điểm, tìm bảng/công thức gây tường ở vị trí đó và ghi vào <code>sim_report.md</code>.</li>
<li><b>Tràn số</b> “có” nghĩa là giá trị vượt giới hạn số của model: kết quả hồ sơ đó không tin được.</li>
</ul>"""
    body = f"""<main>
<h1>{esc(title)}</h1>
<p class="sub">{sub}</p>
{gate_block(gate, tol)}
<h2 id="milestones">Mốc × hồ sơ (phút chơi)</h2>
{milestone_block(profiles, ms, tol)}
<h2 id="chart">Vị trí cao nhất theo phút chơi</h2>
{chart_block(profiles, timelines, stuck)}
<h2 id="final">Trạng thái cuối mỗi hồ sơ</h2>
{final_block(profiles, summary, timelines, ms)}
<h2 id="stuck">Điểm kẹt theo hồ sơ</h2>
{stuck_block(profiles, stuck)}
<h2 id="howto">Cách đọc</h2>
<div class="card howto">{how}</div>
<footer>Sinh bởi scripts/sim_html.py từ kết quả sim_core.py. Trang tự chứa, không tải tài nguyên ngoài.</footer>
</main>"""
    return (f'<!doctype html>\n<html lang="vi"><head><meta charset="utf-8">'
            f'<meta name="viewport" content="width=device-width,initial-scale=1">'
            f'<title>{esc(title)}</title><style>{CSS}</style></head><body>{body}<script>{JS}</script></body></html>\n')


def main():
    ap = argparse.ArgumentParser(description="Báo cáo HTML một file từ thư mục kết quả sim_core.py")
    ap.add_argument("out_dir")
    ap.add_argument("--title", default="Báo cáo simulator")
    ap.add_argument("--tolerance", type=float, default=20.0, help="ngưỡng lệch mục tiêu, %% (mặc định 20)")
    ap.add_argument("-o", "--output")
    a = ap.parse_args()
    if not os.path.isdir(a.out_dir):
        sys.exit(f"không thấy thư mục {a.out_dir}")
    dest = a.output or os.path.join(os.path.dirname(os.path.abspath(a.out_dir)), "sim_report.html")
    with open(dest, "w", encoding="utf-8") as f:
        f.write(build(a.out_dir, a.title, a.tolerance))
    print(dest)


if __name__ == "__main__":
    main()
