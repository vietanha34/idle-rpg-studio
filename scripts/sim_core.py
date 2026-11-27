#!/usr/bin/env python3
"""Lõi simulator tiến trình (ngày) cho bộ skill `idle`.

Lõi không biết công thức của game: nó gọi một `model` (module Python) có các hàm dưới đây.
`default_model.py` là model mặc định cho game bắn tự động có nâng cấp, rút/gộp, Rebirth.
Skill 10 sao chép model vào $D/steps/10_sim/model.py rồi thay các chỗ đánh dấu [I]/PROPOSED bằng công thức của game.
Bộ tham chiếu (scripts/ref.py) cùng kiểu game (`genre` trong sim_config, thiếu = kiểu mặc định) được nạp vào
cfg["_ref"]; `model.sim_config` của bộ là giá trị nền. Không có bộ cùng kiểu thì nạp bộ khởi đầu starter/<genre>/.

Model phải có:
  new_state(cfg)                 -> dict state ban đầu
  buy(state, cfg)                -> list tên món vừa mua (mua tham lam cho tới khi hết tiền)
  attempt_level(state, cfg)      -> (won: bool, seconds: float)   chơi một level ở vị trí hiện tại
  offline(state, cfg, seconds)   -> None    tiến trình khi vắng mặt
  daily(state, cfg, day)         -> None    nguồn theo ngày (điểm danh, nhiệm vụ, IAP của hồ sơ)
  maybe_rebirth(state, cfg)      -> bool    chính sách Rebirth
  spend_meta(state, cfg)         -> list    tiêu tiền cứng / tiền Rebirth (rút, gộp, nâng cấp vĩnh viễn)
  metrics(state, cfg)            -> dict    số đo ghi vào timeline (n, dps, money...)
  milestones(state, cfg)         -> dict tên mốc -> bool đã đạt

Chạy:  python3 sim_core.py --model default_model.py --profiles profiles.yaml --days 30 --out out/ [--jobs N]
Mỗi hồ sơ chạy trong một tiến trình riêng (--jobs, mặc định = số CPU, tối đa số hồ sơ); kết quả giống chạy tuần tự.
"""
import argparse
import concurrent.futures as cf
import csv
import importlib.util
import json
import os
import statistics

import sys

import yaml

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ref import effective_manifest, genres, load_manifest, open_pack, resolve_ref  # noqa: E402


def load_model(path):
    spec = importlib.util.spec_from_file_location("model", path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def run_profile(model, cfg, prof, days):
    """Mô phỏng một hồ sơ. Thời gian: t_play = giây chơi tích cực cộng dồn, t_wall = giây đồng hồ."""
    st = model.new_state(cfg)
    st["profile"] = prof
    log, timeline, reached = [], [], {}
    t_play = 0.0
    sess_n, sess_min = prof["sessions_per_day"], prof["session_minutes"]
    gap = 86400 / sess_n
    for day in range(days):
        model.daily(st, cfg, day)
        for s in range(sess_n):
            t_wall = day * 86400 + s * gap
            if day or s:
                model.offline(st, cfg, gap - sess_min * 60)
            end = t_play + sess_min * 60
            while t_play < end:
                for item in model.buy(st, cfg) + model.spend_meta(st, cfg):
                    log.append((t_play, t_wall, item))
                won, sec = model.attempt_level(st, cfg)
                t_play += sec
                if model.maybe_rebirth(st, cfg):
                    log.append((t_play, t_wall, "rebirth"))
                for name, ok in model.milestones(st, cfg).items():
                    if ok and name not in reached:
                        reached[name] = {"play_min": round(t_play / 60, 2), "day": day + 1, "session": s + 1}
            timeline.append({"day": day + 1, "session": s + 1, "play_min": round(t_play / 60, 2),
                             **model.metrics(st, cfg)})
    return log, timeline, reached


def _worker(model_path, cfg, name, prof, days):
    """Chạy một hồ sơ trong tiến trình con: nạp model mới để state toàn cục (cache) không dùng chung."""
    return name, run_profile(load_model(model_path), cfg, prof, days)


def stuck_points(log, timeline, cfg):
    """Điểm kẹt theo ngưỡng cảnh báo (references/handbook.md): khoảng giữa hai lần mua tăng quá ×3 trong 1 giờ chơi,
    hoặc n (vị trí) không tăng trong `stall_minutes` phút chơi."""
    out = []
    buys = [x for x in log if x[2] != "rebirth"]
    by_hour = {}
    for (t0, _, _), (t1, _, item) in zip(buys, buys[1:]):
        by_hour.setdefault(int(t1 // 3600), []).append(t1 - t0)
    med = {h: statistics.median(v) for h, v in by_hour.items() if v}
    for h in sorted(med):
        if h - 1 in med and med[h - 1] > 0 and med[h] / med[h - 1] > cfg.get("gap_ratio_alert", 3.0):
            out.append({"kind": "buy_gap", "play_hour": h, "detail": f"trung vị {med[h-1]:.0f}s -> {med[h]:.0f}s"})
    stall = cfg.get("stall_minutes", 30)
    best, since, reported = -1, 0.0, set()
    for row in timeline:
        if row.get("best_n", 0) > best:
            best, since = row["best_n"], row["play_min"]
        elif row["play_min"] - since >= stall and best not in reported:
            out.append({"kind": "stall", "play_min": row["play_min"], "day": row["day"], "best_n": best,
                        "detail": f"vị trí cao nhất đứng yên từ phút {since:.0f}"})
            reported.add(best)
    return out


def build_cfg(config_path, model_path, ref=None, quiet=False):
    """cfg cho model: sim_config của bộ tham chiếu cùng kiểu game (hoặc bộ khởi đầu) làm nền, rồi sim_config của game."""
    user = yaml.safe_load(open(config_path, encoding="utf-8")) if config_path else {}
    user = user or {}
    genre = user.get("genre") or genres()["default"]
    manifest = effective_manifest(load_manifest(open_pack(ref) if ref else resolve_ref()), genre)
    if manifest.get("_starter") and not quiet:
        why = f"bộ {manifest['_reference_only']} khác kiểu game, chỉ để tham khảo" if manifest.get("_reference_only") \
            else "không có bộ tham chiếu"
        print(f"[sim] {why}; công thức/bảng còn thiếu lấy từ bộ khởi đầu {manifest['_root']} (PROPOSED)", file=sys.stderr)
    cfg = {}
    base = manifest.get("model", {}).get("sim_config") if manifest else None
    if base and os.path.isfile(os.path.join(manifest["_root"], base)):
        cfg = {k: v for k, v in (yaml.safe_load(open(os.path.join(manifest["_root"], base), encoding="utf-8")) or {}).items()
               if k not in ("rules_ref", "tables")}
    cfg.update(user)
    cfg["_ref"] = manifest
    cfg["_base"] = os.path.dirname(os.path.abspath(config_path or model_path))
    cfg["_plugin"] = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    return cfg


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", required=True)
    ap.add_argument("--profiles", required=True)
    ap.add_argument("--config", help="yaml: hằng số, đường dẫn CSV, mục tiêu mốc")
    ap.add_argument("--days", type=int, default=30)
    ap.add_argument("--out", default="out")
    ap.add_argument("--jobs", type=int, default=0, help="số tiến trình; 1 = tuần tự")
    ap.add_argument("--ref", help="thư mục/zip bộ tham chiếu; mặc định theo IDLE_REF hoặc design/.ref")
    a = ap.parse_args()
    model = load_model(a.model)
    cfg = build_cfg(a.config, a.model, a.ref)
    profiles = yaml.safe_load(open(a.profiles, encoding="utf-8"))["profiles"]
    os.makedirs(a.out, exist_ok=True)
    targets = cfg.get("targets", {})
    ms_rows, stuck_rows, summary = [], [], {}
    jobs = min(a.jobs or os.cpu_count() or 1, len(profiles))
    if jobs > 1:
        with cf.ProcessPoolExecutor(max_workers=jobs) as ex:
            futs = [ex.submit(_worker, os.path.abspath(a.model), cfg, n, p, a.days) for n, p in profiles.items()]
            results = dict(f.result() for f in futs)
    else:
        results = {n: run_profile(model, cfg, p, a.days) for n, p in profiles.items()}
    for name, prof in profiles.items():
        log, timeline, reached = results[name]
        with open(os.path.join(a.out, f"timeline_{name}.csv"), "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=list(timeline[0].keys()))
            w.writeheader(); w.writerows(timeline)
        with open(os.path.join(a.out, f"log_{name}.csv"), "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f); w.writerow(["play_s", "wall_s", "event"]); w.writerows(log)
        for ms, v in reached.items():
            tgt = targets.get(ms)
            dev = None
            if tgt and prof.get("check_targets"):
                dev = round((v["play_min"] - tgt) / tgt * 100, 1)
            ms_rows.append({"profile": name, "milestone": ms, **v, "target_min": tgt, "deviation_pct": dev})
        for sp in stuck_points(log, timeline, cfg):
            stuck_rows.append({"profile": name, **sp})
        summary[name] = {"final": timeline[-1], "milestones": len(reached)}
    for fn, rows in (("milestones.csv", ms_rows), ("stuck_points.csv", stuck_rows)):
        with open(os.path.join(a.out, fn), "w", newline="", encoding="utf-8") as f:
            keys = sorted({k for r in rows for k in r}, key=lambda k: (k != "profile", k)) if rows else ["profile"]
            w = csv.DictWriter(f, fieldnames=keys); w.writeheader(); w.writerows(rows)
    bad = [r for r in ms_rows if r["deviation_pct"] is not None and abs(r["deviation_pct"]) > cfg.get("tolerance_pct", 20)]
    missed = [(n, m) for n, p in profiles.items() if p.get("check_targets") for m in targets
              if not any(r["profile"] == n and r["milestone"] == m for r in ms_rows)]
    summary["gate"] = {"pass": not bad and not missed,
                       "off_target": [(r["profile"], r["milestone"], r["deviation_pct"]) for r in bad],
                       "not_reached": missed, "stuck_points": len(stuck_rows),
                       "overflow_profiles": [n for n in profiles if summary[n]["final"].get("overflow")]}
    with open(os.path.join(a.out, "summary.json"), "w", encoding="utf-8") as f:
        json.dump(summary, f, ensure_ascii=False, indent=2)
    print(json.dumps(summary["gate"], ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
