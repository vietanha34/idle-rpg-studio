#!/usr/bin/env python3
"""Playground: một trang HTML tự chứa để "chơi thử" bản thiết kế hiện tại (lệnh /idle:playground).

Không chép công thức sang JS. Script dựng cfg đúng như sim_core.main (genre từ sim_config, bộ tham chiếu hiệu lực
hoặc bộ khởi đầu, sim_config nền của bộ), nạp model của kiểu game, rồi TÍNH SẴN bảng tra bằng chính hàm của
model / rules_ref (HP mỗi vị trí, giá và hệ số nâng cấp mỗi cấp, sức mạnh mỗi bậc, lợi Rebirth, offline...).
Trang JS chỉ chạy vòng lặp thời gian thực trên các bảng này: đó là bản xấp xỉ vòng lặp của model, trang có ghi rõ.

Chạy:
  playground.py [--design D] [--config sim_config.yaml] [--model model.py] [--ref PATH] [--genre G]
                [-o out.html] [--positions N] [--levels L]
Mặc định: $D/steps/10_sim/sim_config.yaml + model.py nếu có; không thì mẫu sim_config của kiểu game trong
templates/sim + model của kiểu + bộ khởi đầu (chạy được trên thiết kế mới, hoặc không có thiết kế: --genre).
Ghi $D/steps/10_sim/playground.html, hoặc ./playground.html khi không có thiết kế (chế độ mẫu).

Lược đồ JSON nhúng (<script type="application/json" id="pg-data">), chung cho mọi kiểu game:
  version, genre, label, title, generated, sources{config, model, ref, base}, notes[] (chỗ xấp xỉ)
  terms{enemy, hp, stage, level, boss, power, weapon, draw, merge, unit, upgrade, rebirth, offline, fail}
  currencies{soft, soft2|null, hard, meta|null}                       tên hiển thị
  combat{mode: "window"|"none"|"ratio", level_delay, battle_s, ref_seconds, req_label,
         fail{mode: "retreat"|"farm"|"none", levels, within_stage, reward_share}}
         window: thua nếu HP/sức mạnh > window giây; none: không thua (kẹt); ratio: thắng nếu sức mạnh ≥ HP,
         trận dài battle_s / clamp(sức mạnh/HP, 0.5, 3)
  positions[i]{n, stage, level, label, hp, reward, reward2, boss, window|null, hard, enemies}
         i = thứ tự tiến trình (0..N-1); n = vị trí của model (stage·10+level, zone·nodes+node, stage)
  units{base, bare_power, max}                số đơn vị ra trận; bare_power = sức mạnh đơn vị không có món
  grades[g]{name, power, interval|null}       sức mạnh một món bậc g (bậc 0 = thấp nhất)
  stars{mult[s], copies[s]} | null            hero_squad: hệ số sao, bản trùng cần để lên sao s+1
  cooldown_clamp [lo, hi] | null              defense: cooldown = clamp(interval / tốc, lo, hi)
  upgrades[]{id, label, effect: "power"|"speed"|"reward"|"units", cost[lv], cost2[lv]|null, value[lv],
             max_lv, scale: "flat"|"per_unit", cap_by_stars[s]|null}
             value[lv] = hệ số nhân ở cấp lv (units: số đơn vị cộng thêm); cost[lv] = giá lên lv+1
  autobuy: "cheapest" | "single"              chính sách mua tham lam của model
  inventory{size, start[{g, s, c, key}]}
  draw{cost, currency, odds[{g, pct}], pity|null, pool{g: số mẫu}|null, enabled}
  merge{mode: "pair"|"copies", max_grade, enabled}
  rebirth{enabled, gain[i], gain_basis: "run"|"ever", tracks[]{id, label, effect, price[lv], value[lv], max_lv},
          auto{after_fails, min_gain, k_ratio, stall_s}}
  open{Draw: i, Rebirth: i}                   vị trí (chỉ số i) mở tính năng
  offline{mode: "clear"|"power"|"best_reward", efficiency, cap_s, per_s, hard_per_h}
  daily_hard[], thresholds{gap_ratio_alert, stall_minutes}, hints{khóa thanh trượt: chỗ áp vào thiết kế}
Kèm <script type="application/json" id="pg-flow">: kịch bản tân thủ {steps, rules, dialog, source} lấy từ
$D/steps/11_journey/OnboardingFlow.csv + UnlockRules.csv (lời thoại từ $D/steps/02_story/dialog.csv), hoặc mẫu
templates/onboarding/ khi dùng --flow template; null khi không có (--flow none). Trang chạy kịch bản bằng cùng
ngôn ngữ biểu thức với scripts/onboarding_check.py.
"""
import argparse
import copy
import datetime as dt
import json
import math
import os
import random
import sys

import yaml

HERE = os.path.dirname(os.path.abspath(__file__))
PLUGIN = os.path.dirname(HERE)
sys.path.insert(0, HERE)
from ref import effective_manifest, genres, load_manifest, open_pack, resolve_ref  # noqa: E402
from sim_core import load_model  # noqa: E402

TEMPLATE = os.path.join(PLUGIN, "templates", "playground", "playground.html")
BIG = 1e300


def finite(*xs):
    return all(isinstance(x, (int, float)) and math.isfinite(x) and abs(x) < BIG for x in xs)


def safe(fn, *args, default=None):
    try:
        v = fn(*args)
        return v if not isinstance(v, (int, float)) or finite(v) else default
    except (OverflowError, ZeroDivisionError, ValueError, KeyError, IndexError, TypeError):
        return default


def series(fn, n_max, stop_none=True):
    """[fn(0), fn(1), ...] tới khi tràn số / vô hạn hoặc đủ n_max."""
    out = []
    for i in range(n_max):
        v = safe(fn, i)
        if v is None:
            if stop_none:
                break
            v = None
        out.append(v)
    return out


def r6(x):
    """Rút gọn số cho JSON (6 chữ số có nghĩa)."""
    if x is None or not isinstance(x, float) or x == 0 or not math.isfinite(x):
        return x
    return float(f"{x:.6g}")


# ---------- dựng cfg như sim_core.main ----------

def resolve_design(arg):
    if arg:
        return os.path.abspath(arg)
    cur = os.path.join("design", ".current")
    if os.path.isfile(cur):
        slug = open(cur, encoding="utf-8").read().strip()
        if slug:
            return os.path.abspath(os.path.join("design", slug))
    return None


def build_cfg(config_path, model_path, ref_arg, base_dir, genre_arg=None):
    user = yaml.safe_load(open(config_path, encoding="utf-8")) or {} if config_path else {}
    if genre_arg:
        user["genre"] = genre_arg
    gs = genres()
    genre = user.get("genre") or gs["default"]
    manifest = effective_manifest(load_manifest(open_pack(ref_arg) if ref_arg else resolve_ref()), genre)
    cfg = {}
    base = manifest.get("model", {}).get("sim_config") if manifest else None
    if base and os.path.isfile(os.path.join(manifest["_root"], base)):
        cfg = {k: v for k, v in (yaml.safe_load(open(os.path.join(manifest["_root"], base), encoding="utf-8")) or {}).items()
               if k not in ("rules_ref", "tables")}
    cfg.update(user)
    cfg["_ref"] = manifest
    cfg["_base"] = base_dir or os.path.dirname(os.path.abspath(config_path or model_path))
    cfg["_plugin"] = PLUGIN
    return cfg, genre, manifest


def pick_inputs(a):
    """(config, model, base_dir, design_dir, genre) theo mặc định đã mô tả ở docstring."""
    gs = genres()
    d = None if a.genre and not a.design else resolve_design(a.design)
    sim_dir = os.path.join(d, "steps", "10_sim") if d else None
    config = a.config
    if not config and sim_dir and os.path.isfile(os.path.join(sim_dir, "sim_config.yaml")) and not a.genre:
        config = os.path.join(sim_dir, "sim_config.yaml")
    genre = a.genre
    if not genre and config:
        genre = (yaml.safe_load(open(config, encoding="utf-8")) or {}).get("genre")
    genre = genre or gs["default"]
    g = gs["genres"].get(genre)
    if not g:
        sys.exit(f"Kiểu game `{genre}` không có trong references/genres.yaml")
    base_dir = None
    if not config:
        config = os.path.join(PLUGIN, g["sim_config"])
        base_dir = sim_dir  # thiết kế mới: đường dẫn tương đối (06_formulas, data) tính từ steps/10_sim nếu có
    model = a.model
    if not model and sim_dir and os.path.isfile(os.path.join(sim_dir, "model.py")) and not a.genre:
        model = os.path.join(sim_dir, "model.py")
    model = model or os.path.join(PLUGIN, g["sim_model"])
    return config, model, base_dir, d, genre


# ---------- adapter: defense_shooter (default_model + rules_ref) ----------

def adapt_defense(m, cfg, N, L):
    r = m.rr(cfg)
    st = m.new_state(cfg)
    notes = []
    hard_k, reb_k = m.K(cfg, "hard"), m.K(cfg, "rebirth_cur")
    positions, stage = [], 0
    while len(positions) < N:
        lv_n = safe(r.levels_of, stage)
        if not lv_n:
            break
        stop = False
        for lv in range(int(lv_n)):
            st["stage"], st["level"] = stage, lv
            try:
                hp, money, window = m.level_numbers(st, cfg)
            except (OverflowError, ValueError):
                stop = True
                break
            if not finite(hp, money, window):
                stop = True
                break
            w, wc = m.wave_row(st), st["_wave_cols"]
            boss = lv == lv_n - 1
            try:
                count = int(m._num(w, wc, "wave_count") * m._num(w, wc, "enemy_count"))
                boss = boss or m._num(w, wc, "boss_hp_mul") != 100
            except KeyError:
                count = 8
            n = safe(r.composite, stage, lv) if hasattr(r._m, r._api.get("composite", "composite")) else stage * 10 + lv
            positions.append({"n": n, "stage": stage, "level": lv, "label": f"{stage + 1}-{lv + 1}",
                              "hp": r6(hp), "reward": r6(money), "reward2": 0, "boss": bool(boss),
                              "window": r6(window), "hard": cfg.get("boss_clear_hard", 150) if lv == lv_n - 1 else 0,
                              "enemies": max(1, min(count, 40))})
            if len(positions) >= N:
                break
        if stop:
            break
        stage += 1
    if len(positions) < N:
        notes.append(f"Bảng vị trí dừng ở {len(positions)} vì số tràn (vượt float).")

    # nâng cấp: giá bằng upgrade_price nếu rules_ref có, không thì dò bằng buy_all_affordable
    kinds = list(st["upgrades"].keys())
    costs = {k: [] for k in kinds}
    if hasattr(r._m, r._api.get("upgrade_price", "upgrade_price")):
        for k in kinds:
            costs[k] = series(lambda lv, k=k: r.upgrade_price(k, lv), L)
    else:
        costs = trace_costs(r, m.new_state(cfg), kinds, L)
        notes.append("rules_ref không có upgrade_price: giá nâng cấp dò lại bằng buy_all_affordable (mua tham lam).")
    val = {"Power": lambda lv: m.curve(cfg, lv) / 100, "AtkSpeed": lambda lv: m.atk_speed_pct(cfg, lv) / 100,
           "Money": lambda lv: m.curve(cfg, lv) / 100}
    eff = {"Power": "power", "AtkSpeed": "speed", "Money": "reward"}
    lab = {"Power": "Sức mạnh", "AtkSpeed": "Tốc bắn", "Money": "Thu nhập"}
    upgrades = []
    for k in kinds:
        c = costs[k]
        values = series(val.get(k, lambda lv: 1.0), len(c) + 1)
        n_lv = min(len(c), len(values) - 1)
        upgrades.append({"id": k, "label": lab.get(k, k), "effect": eff.get(k, "power"),
                         "cost": [r6(x) for x in c[:n_lv]], "cost2": None,
                         "value": [r6(x) for x in values[:n_lv + 1]], "max_lv": n_lv, "scale": "flat",
                         "cap_by_stars": None})

    # vũ khí -> bậc
    by_g = {}
    for gid, w in st["weapons"].items():
        by_g.setdefault(int(r.grade_of(gid)), []).append(w)
    max_grade = int(cfg.get("max_grade", 12))
    grades = []
    for g in range(0, max(by_g) + 1 if by_g else 1):
        ws = by_g.get(g) or by_g[max(x for x in by_g if x <= g)]
        p = sum(w["dmg"] / w["interval"] for w in ws) / len(ws)
        it = sum(w["interval"] for w in ws) / len(ws)
        grades.append({"name": f"Bậc {g}", "power": r6(p), "interval": r6(it)})
    first = min(st["weapons"])

    # rút: dò phân phối bậc bằng chính r.draw
    probe = m.new_state(cfg)
    probe["stage_value_max"] = probe["rebirth_stage_value_max"] = 10 ** 6
    rng, hist, tot = random.Random(7), {}, 0
    for _ in range(3000):
        probe[hard_k] = 1e12
        if None not in probe["inventory"]:
            probe["inventory"] = [None] * len(probe["inventory"])
        g = safe(r.draw, probe, rng)
        if g is None:
            break
        hist[int(r.grade_of(g))] = hist.get(int(r.grade_of(g)), 0) + 1
        tot += 1
    odds = [{"g": g, "pct": round(c / tot * 100, 2)} for g, c in sorted(hist.items())] if tot else []
    draw_cost = cfg.get("draw_cost", safe(lambda: r.draw_cost) or 100)
    # gộp: thử hai món bậc 0
    probe["inventory"] = [None] * len(probe["inventory"])
    probe["inventory"][0] = probe["inventory"][1] = first
    mres = safe(r.merge, probe, 0, 1, random.Random(1))
    merge_ok = mres is not None and int(r.grade_of(mres)) == int(r.grade_of(first)) + 1
    if not merge_ok:
        notes.append("r.merge(bậc g, bậc g) không cho bậc g+1: nút gộp tắt.")

    # Rebirth
    tracks = []
    max_unit_lv = int(cfg.get("max_units", 10)) - 1
    for k, label, e in (("Damage", "Sát thương vĩnh viễn", "power"), ("Money", "Thu nhập vĩnh viễn", "reward"),
                        ("Unit", "Thêm đơn vị", "units")):
        lim = max_unit_lv if k == "Unit" else L
        price = series(lambda lv, k=k: r.rebirth_price(k, lv), lim)
        if k == "Unit":
            value = list(range(len(price) + 1))
        else:
            value = series(lambda lv, k=k: 1 + r.rebirth_value(k, lv) / 100, len(price) + 1)
        n_lv = min(len(price), len(value) - 1)
        tracks.append({"id": k, "label": label, "effect": e, "price": [r6(x) for x in price[:n_lv]],
                       "value": [r6(float(x)) for x in value[:n_lv + 1]], "max_lv": n_lv})
    gain = [r6(float(safe(r.rebirth_gain, p["n"], default=0) or 0)) for p in positions]

    def idx_of(n):
        for i, p in enumerate(positions):
            if p["n"] >= n:
                return i
        return len(positions)

    open_ = {}
    for feat in ("Draw", "Rebirth"):
        ov = safe(r.open_value, feat)
        open_[feat] = idx_of(ov) if ov is not None else 0

    # offline: dò hiệu suất và trần bằng chính offline_run
    o = m.new_state(cfg)
    o["money"] = 0.0
    r.offline_run(o, 3600, 1.0, 1.0)
    eff_off = o["money"] / 3600
    o["money"] = 0.0
    r.offline_run(o, 10 ** 8, 1.0, 1.0)
    cap_s = o["money"] / eff_off if eff_off > 0 else 0
    tpc_extra = safe(r.offline_time_per_clear, 0, 0, default=0) or 0

    lo_hi = cfg.get("cooldown_clamp", [0.05, 2.0])
    notes += ["HP một level = HP địch × số địch (+ boss ở level cuối), như level_numbers của model; trận đánh là "
              "HP ÷ DPS so với cửa sổ thời gian, không mô phỏng đạn.",
              "Mỗi bậc vũ khí lấy trung bình các mẫu (variant) trong bảng vũ khí.",
              "Rebirth tự động: sau ≥ rebirth_after_fails lần thua liên tiếp và lợi ≥ rebirth_min_gain (như maybe_rebirth).",
              f"Offline: tiền một lần qua level ÷ (thời gian qua level + {tpc_extra:g} s) × hiệu suất {eff_off:g}, tối đa "
              f"{cap_s / 3600:g} giờ (dò từ offline_run)."]
    return {
        "terms": {"enemy": "địch", "hp": "HP", "stage": "Stage", "level": "Level", "boss": "Boss", "power": "DPS",
                  "weapon": "vũ khí", "draw": "Rút", "merge": "Gộp", "unit": "đơn vị bắn", "upgrade": "Nâng cấp",
                  "rebirth": "Rebirth", "offline": "Offline", "fail": "Thua"},
        "currencies": {"soft": "Tiền", "soft2": None, "hard": "Tiền cứng", "meta": "Tiền Rebirth"},
        "combat": {"mode": "window", "level_delay": float(getattr(r, "STAGE_CLEAR_DELAY", 1.5)), "battle_s": None,
                   "ref_seconds": None, "req_label": "DPS cần (HP ÷ cửa sổ)",
                   "fail": {"mode": "retreat", "levels": int(getattr(r._m, "FAIL_RETREAT_LEVELS", 1)),
                            "within_stage": True, "reward_share": float(getattr(r._m, "FAIL_MONEY_SHARE", 0.0))}},
        "positions": positions,
        "units": {"base": 1, "bare_power": 0, "max": int(cfg.get("max_units", 10))},
        "grades": grades, "stars": None, "cooldown_clamp": lo_hi,
        "upgrades": upgrades, "autobuy": "cheapest",
        "inventory": {"size": len(st["inventory"]), "start": [{"g": int(r.grade_of(first)), "s": 0, "c": 0}]},
        "draw": {"cost": draw_cost, "currency": "hard", "odds": odds, "pity": None, "pool": None, "enabled": bool(odds)},
        "merge": {"mode": "pair", "max_grade": min(max_grade, len(grades) - 1), "enabled": merge_ok},
        "rebirth": {"enabled": True, "gain": gain, "gain_basis": "run", "tracks": tracks,
                    "auto": {"after_fails": cfg.get("rebirth_after_fails", 3), "min_gain": cfg.get("rebirth_min_gain", 10),
                             "k_ratio": 0, "stall_s": 0}},
        "open": open_,
        "offline": {"mode": "clear", "efficiency": r6(eff_off), "cap_s": r6(cap_s), "per_s": None,
                    "hard_per_h": 0, "extra_s": tpc_extra},
        "hints": {"hp": "HP_BASE / stage_health (rules_ref) hoặc enemy_hp_mul (bảng wave)",
                  "hp_growth": "HP_GROWTH (rules_ref): nhân thêm k mỗi stage",
                  "reward": "MONEY_BASE / stage_money (rules_ref)",
                  "cost": "UPGRADE_BASE (rules_ref)", "cost_growth": "UPGRADE_GROWTH (rules_ref): nhân thêm c mỗi cấp",
                  "boss": "BOSS_MULT / boss_health (rules_ref)", "odds": "DRAW_GRADE_PCT (rules_ref)",
                  "offline": "OFFLINE_EFFICIENCY (rules_ref)"},
        "notes": notes,
    }


def trace_costs(r, st, kinds, L):
    """Dò giá từng cấp khi rules_ref chỉ có buy_all_affordable: tìm số tiền nhỏ nhất mua được đúng một món."""
    costs = {k: [] for k in kinds}
    for _ in range(L * len(kinds)):
        def bought(money):
            s = copy.deepcopy({k: v for k, v in st.items() if k != "rng"})
            s["money"] = money
            try:
                r.buy_all_affordable(s)
            except OverflowError:
                pass
            return [k for k in kinds if s["upgrades"][k] != st["upgrades"][k]]
        if not bought(BIG):
            break
        lo, hi = 0.0, BIG
        for _ in range(200):
            mid = math.sqrt(max(lo, 1e-12) * hi) if hi / max(lo, 1e-12) > 4 else (lo + hi) / 2
            if bought(mid):
                hi = mid
            else:
                lo = mid
            if hi - lo <= 1e-9 * hi:
                break
        k = bought(hi)[0]
        if st["upgrades"][k] >= L:
            break
        costs[k].append(hi)
        st["upgrades"][k] += 1
    return costs


# ---------- adapter: resource_depletion ----------

def adapt_depletion(m, cfg, N, L):
    p = m.P(cfg)
    F = m.F
    npz = int(p.get("nodes_per_zone", 20))
    positions = []
    for i in range(N):
        z, nd = divmod(i, npz)
        hp = safe(F, cfg, "node_hp", z, nd)
        val = safe(F, cfg, "node_value", z)
        if hp is None or val is None or not finite(hp * val):
            break
        positions.append({"n": i, "stage": z, "level": nd, "label": f"{z + 1}-{nd + 1}", "hp": r6(hp),
                          "reward": r6(hp * val), "reward2": 0, "boss": nd == npz - 1, "window": None,
                          "hard": p.get("zone_clear_hard", 100) if nd == npz - 1 else 0, "enemies": 1})
    ups = p.get("upgrades", {})
    upgrades = []
    lab = {"Power": "Sức khai thác", "Speed": "Tốc độ", "Income": "Giá trị"}
    eff = {"Power": "power", "Speed": "speed", "Income": "reward"}
    for k in m.UPG:
        cost = series(lambda lv, k=k: F(cfg, "upgrade_cost", k, lv), L)
        value = series(lambda lv, k=k: F(cfg, "upgrade_value", k, lv), len(cost) + 1)
        if k == "Speed":   # model ngừng mua Speed khi chạm trần
            cap = ups.get("Speed", {}).get("cap", 4.0)
            stop = next((i for i, v in enumerate(value) if v >= cap), None)
            if stop is not None:
                cost, value = cost[:stop], value[:stop + 1]
        n_lv = min(len(cost), len(value) - 1)
        upgrades.append({"id": k, "label": lab[k], "effect": eff[k], "cost": [r6(x) for x in cost[:n_lv]],
                         "cost2": None, "value": [r6(x) for x in value[:n_lv + 1]], "max_lv": n_lv,
                         "scale": "flat", "cap_by_stars": None})
    w = p.get("workers", {})
    wmax = int(w.get("max", 10))
    wc = series(lambda lv: F(cfg, "worker_cost", lv + 1), wmax - 1)
    upgrades.append({"id": "Workers", "label": "Thợ", "effect": "units", "cost": [r6(x) for x in wc], "cost2": None,
                     "value": list(range(len(wc) + 1)), "max_lv": len(wc), "scale": "flat", "cap_by_stars": None})
    t = p.get("tools", {})
    chop = p.get("chop_base", 1.0)
    mg = int(t.get("max_grade", 12))
    grades = [{"name": f"Bậc {g}", "power": r6(chop * F(cfg, "tool_mult", g)), "interval": None} for g in range(mg + 1)]
    g0 = t.get("draw_grade0_pct", 80)
    rb = p.get("rebirth", {})
    tracks = []
    for k, label, e in (("Power", "Sức khai thác vĩnh viễn", "power"), ("Income", "Giá trị vĩnh viễn", "reward")):
        price = series(lambda lv, k=k: F(cfg, "rebirth_price", k, lv), L)
        value = series(lambda lv, k=k: F(cfg, "rebirth_value", k, lv), len(price) + 1)
        n_lv = min(len(price), len(value) - 1)
        tracks.append({"id": k, "label": label, "effect": e, "price": [r6(x) for x in price[:n_lv]],
                       "value": [r6(x) for x in value[:n_lv + 1]], "max_lv": n_lv})
    gain = [r6(float(safe(F, cfg, "rebirth_gain", q["n"], default=0) or 0)) for q in positions]
    o = p.get("offline", {})
    notes = ["Mỗi nút là một mục tiêu; tiền = độ bền × giá trị của khu (chuỗi chế biến không mô phỏng ở đây)."
             if not p.get("chain", {}).get("enabled") else
             "Chuỗi chế biến đang bật trong sim_config nhưng playground bỏ qua (tiền nhận ngay).",
             "Không có thua: 'kẹt' = khai thác một nút quá lâu. Biểu đồ tường dùng sức khai thác cần để hết nút trong "
             f"{p.get('step_s', 30):g} s.",
             "Rebirth tự động như maybe_rebirth: từ khu open_zone, lợi ≥ k_ratio × tiền Rebirth đang giữ, đứng yên ≥ stall_s.",
             "Offline: sức khai thác × hiệu suất × thời gian, chỉ ra tiền" + ("" if not o.get("progress") else " (model có tiến khu, ở đây không)") + "."]
    return {
        "terms": {"enemy": "nút", "hp": "Độ bền", "stage": "Khu", "level": "Nút", "boss": "Nút lớn",
                  "power": "Sức khai thác", "weapon": "dụng cụ", "draw": "Rút dụng cụ", "merge": "Gộp",
                  "unit": "thợ", "upgrade": "Nâng cấp", "rebirth": "Rebirth", "offline": "Offline", "fail": "Kẹt"},
        "currencies": {"soft": "Tiền", "soft2": None, "hard": "Tiền cứng", "meta": "Tiền Rebirth"},
        "combat": {"mode": "none", "level_delay": float(p.get("node_delay_s", 0.5)), "battle_s": None,
                   "ref_seconds": float(p.get("step_s", 30)), "req_label": f"Sức cần (độ bền ÷ {p.get('step_s', 30):g} s)",
                   "fail": {"mode": "none", "levels": 0, "within_stage": True, "reward_share": 0}},
        "positions": positions,
        "units": {"base": 1, "bare_power": r6(chop), "max": wmax},
        "grades": grades, "stars": None, "cooldown_clamp": None,
        "upgrades": upgrades, "autobuy": "cheapest",
        "inventory": {"size": int(t.get("inventory", 30)), "start": [{"g": 0, "s": 0, "c": 0}]},
        "draw": {"cost": cfg.get("draw_cost", 100), "currency": "hard", "odds": [{"g": 0, "pct": g0}, {"g": 1, "pct": 100 - g0}],
                 "pity": None, "pool": None, "enabled": bool(t.get("enabled", True))},
        "merge": {"mode": "pair", "max_grade": mg, "enabled": bool(t.get("enabled", True))},
        "rebirth": {"enabled": True, "gain": gain, "gain_basis": "ever", "tracks": tracks,
                    "auto": {"after_fails": 0, "min_gain": cfg.get("rebirth_min_gain", 1),
                             "k_ratio": rb.get("k_ratio", 1.0), "stall_s": rb.get("stall_s", 120)}},
        "open": {"Draw": 0, "Rebirth": min(len(positions), int(rb.get("open_zone", 2)) * npz)},
        "offline": {"mode": "power", "efficiency": o.get("efficiency", 0.5), "cap_s": o.get("cap_h", 8) * 3600,
                    "per_s": None, "hard_per_h": 0, "extra_s": 0},
        "hints": {"hp": "depletion.hp_base", "hp_growth": "depletion.zone_hp_mult (nhân thêm k mỗi khu)",
                  "reward": "depletion.value_base", "cost": "depletion.upgrades.*.cost_base",
                  "cost_growth": "depletion.upgrades.*.cost_growth (nhân thêm c mỗi cấp)",
                  "boss": "độ bền nút cuối khu (node_hp)", "odds": "depletion.tools.draw_grade0_pct",
                  "offline": "depletion.offline.efficiency"},
        "notes": notes,
    }


# ---------- adapter: hero_squad ----------

def adapt_squad(m, cfg, N, L):
    p = m.P(cfg)
    F = m.F
    chap = int(p.get("chapter_len", 10))
    positions = []
    for n in range(N):
        sp = safe(F, cfg, "stage_power", n)
        rw = safe(F, cfg, "stage_reward", n)
        if sp is None or rw is None or not finite(sp, *rw):
            break
        boss = (n + 1) % chap == 0
        positions.append({"n": n, "stage": n, "level": 0, "label": f"{n + 1}", "hp": r6(sp), "reward": r6(rw[0]),
                          "reward2": r6(rw[1]), "boss": boss, "window": None,
                          "hard": p.get("first_clear_gems", 20) * (3 if boss else 1), "enemies": int(p.get("team_size", 5))})
    rar = list(m.RARITIES)
    base_p = [F(cfg, "hero_power", rr, 0, 0) for rr in rar]
    grades = [{"name": rr, "power": r6(bp), "interval": None} for rr, bp in zip(rar, base_p)]
    copies = p.get("stars", {}).get("copies", [1, 2, 3, 5, 8])
    n_st = len(copies)
    star_mult = [r6(F(cfg, "hero_power", rar[0], 0, s) / base_p[0]) for s in range(n_st + 1)]
    star_cost = [F(cfg, "star_cost", s) for s in range(n_st)]
    cap_max = max(F(cfg, "level_cap", s) for s in range(n_st + 1))
    lim = min(L, int(cap_max))
    lc = series(lambda lv: F(cfg, "level_cost", lv), lim)
    val = series(lambda lv: F(cfg, "hero_power", rar[0], lv, 0) / base_p[0], len(lc) + 1)
    n_lv = min(len(lc), len(val) - 1)
    upgrades = [{"id": "Level", "label": "Cấp đội", "effect": "power", "cost": [r6(c[0]) for c in lc[:n_lv]],
                 "cost2": [r6(c[1]) for c in lc[:n_lv]], "value": [r6(x) for x in val[:n_lv + 1]], "max_lv": n_lv,
                 "scale": "per_unit", "cap_by_stars": [int(F(cfg, "level_cap", s)) for s in range(n_st + 1)]}]
    s = p.get("summon", {})
    rng, hist, tot = random.Random(3), {}, 0
    for _ in range(20000):
        r_ = F(cfg, "summon_rarity", rng.random(), 0)
        hist[r_] = hist.get(r_, 0) + 1
        tot += 1
    odds = [{"g": rar.index(k), "pct": round(v / tot * 100, 2)} for k, v in sorted(hist.items(), key=lambda kv: rar.index(kv[0]))]
    pool = s.get("pool", {"R": 12, "SR": 10, "SSR": 6})
    start = [{"g": rar.index(rr), "s": 0, "c": 0, "key": f"{rr}{i}"} for i, rr in enumerate(p.get("start_heroes", ["R", "R"]))]
    a = p.get("afk", {})
    notes = ["Cấp đội dùng chung cho cả đội (model lên cấp từng anh hùng theo Δ sức mạnh / vàng); giá ×số anh hùng trong đội.",
             "Trận: thắng nếu sức mạnh đội ≥ sức mạnh địch; thời gian battle_s ÷ clamp(tỉ lệ, 0,5, 3) như model.",
             "Thua: farm stage trước với farm_share phần thưởng rồi thử lại.",
             "Trần cấp theo sao thấp nhất trong đội (level_cap). Không có Rebirth: nút Rebirth tắt.",
             "Rương AFK: thưởng stage cao nhất mỗi clear_equiv_s giây + ngọc mỗi giờ, tối đa cap_h giờ."]
    return {
        "terms": {"enemy": "địch", "hp": "Sức mạnh địch", "stage": "Stage", "level": "", "boss": "Boss",
                  "power": "Sức mạnh đội", "weapon": "anh hùng", "draw": "Triệu hồi", "merge": "Lên sao",
                  "unit": "anh hùng", "upgrade": "Lên cấp", "rebirth": "Rebirth", "offline": "Rương AFK", "fail": "Thua"},
        "currencies": {"soft": "Vàng", "soft2": "Kinh nghiệm", "hard": "Ngọc", "meta": None},
        "combat": {"mode": "ratio", "level_delay": float(p.get("stage_delay_s", 2.0)), "battle_s": float(p.get("battle_s", 25)),
                   "ref_seconds": None, "req_label": "Sức mạnh địch",
                   "fail": {"mode": "farm", "levels": 0, "within_stage": False, "reward_share": float(p.get("farm_share", 0.5))}},
        "positions": positions,
        "units": {"base": int(p.get("team_size", 5)), "bare_power": 0, "max": int(p.get("team_size", 5))},
        "grades": grades, "stars": {"mult": star_mult, "copies": star_cost}, "cooldown_clamp": None,
        "upgrades": upgrades, "autobuy": "single",
        "inventory": {"size": 999, "start": start},
        "draw": {"cost": s.get("cost_gems", 300), "currency": "hard", "odds": odds, "pity": s.get("pity", 30),
                 "pool": {str(rar.index(k)): v for k, v in pool.items() if k in rar}, "enabled": True},
        "merge": {"mode": "copies", "max_grade": len(rar) - 1, "enabled": True},
        "rebirth": {"enabled": False, "gain": [0] * len(positions), "gain_basis": "run", "tracks": [],
                    "auto": {"after_fails": 0, "min_gain": 0, "k_ratio": 0, "stall_s": 0}},
        "open": {"Draw": 0, "Rebirth": len(positions)},
        "offline": {"mode": "best_reward", "efficiency": 1.0, "cap_s": a.get("cap_h", 12) * 3600,
                    "per_s": 1.0 / a.get("clear_equiv_s", 60), "hard_per_h": a.get("gems_per_h", 10), "extra_s": 0},
        "hints": {"hp": "squad.power_base", "hp_growth": "squad.power_growth (nhân thêm k mỗi stage)",
                  "reward": "squad.gold_base / xp_base", "cost": "squad.level.gold_base / xp_base",
                  "cost_growth": "squad.level.cost_growth (nhân thêm c mỗi cấp)", "boss": "squad.boss_mult",
                  "odds": "squad.summon.rates", "offline": "squad.afk.clear_equiv_s (nghịch đảo)"},
        "notes": notes,
    }


ADAPTERS = {"defense_shooter": adapt_defense, "resource_depletion": adapt_depletion, "hero_squad": adapt_squad}


def model_kind(m, genre):
    """Chọn adapter theo hàm có trong model (model.py của thiết kế có thể là bản chép của model nào đó)."""
    if hasattr(m, "level_numbers") and hasattr(m, "rr"):
        return "defense_shooter"
    if hasattr(m, "team_power"):
        return "hero_squad"
    if hasattr(m, "UPG") and hasattr(m, "P"):
        return "resource_depletion"
    return genre


def build_data(config, model_path, ref_arg, base_dir, genre, N=400, L=400):
    cfg, genre, manifest = build_cfg(config, model_path, ref_arg, base_dir, genre)
    m = load_model(model_path)
    kind = model_kind(m, genre)
    if kind not in ADAPTERS:
        sys.exit(f"Chưa có adapter playground cho kiểu `{kind}` (có: {', '.join(ADAPTERS)}).")
    data = ADAPTERS[kind](m, cfg, N, L)
    if not data["positions"]:
        sys.exit("Model không cho vị trí nào (HP/tiền vị trí đầu không hữu hạn).")
    gs = genres()["genres"]
    data.update({
        "version": 1, "genre": kind, "label": (gs.get(kind) or {}).get("label", kind),
        "generated": dt.datetime.now().isoformat(timespec="seconds"),
        "sources": {"config": os.path.abspath(config) if config else None, "model": os.path.abspath(model_path),
                    "ref": manifest.get("name") if manifest else None, "starter": bool(manifest.get("_starter")) if manifest else False,
                    "base": cfg["_base"]},
        "daily_hard": list(cfg.get("daily_hard", [70, 200, 400, 600, 800, 1000, 1500])),
        "thresholds": {"gap_ratio_alert": cfg.get("gap_ratio_alert", 3.0), "stall_minutes": cfg.get("stall_minutes", 30)},
    })
    return data


def _rows(p):
    if not p or not os.path.isfile(p):
        return None
    import csv
    with open(p, encoding="utf-8-sig", newline="") as f:
        return [{k: (v or "").strip() for k, v in r.items() if k} for r in csv.DictReader(f)]


def load_flow(mode, d):
    """mode: auto | template | none | <thư mục chứa OnboardingFlow.csv>."""
    if mode == "none":
        return None
    tpl = os.path.join(PLUGIN, "templates", "onboarding")
    if mode == "template":
        src = tpl
    elif mode and mode != "auto":
        src = mode
    else:
        src = os.path.join(d, "steps", "11_journey") if d else None
        if not src or not os.path.isfile(os.path.join(src, "OnboardingFlow.csv")):
            return None
    steps = _rows(os.path.join(src, "OnboardingFlow.csv"))
    if not steps:
        return None
    dialog = {}
    for r in (_rows(os.path.join(d, "steps", "02_story", "dialog.csv")) if d else None) or []:
        if r.get("key"):
            dialog[r["key"]] = {"speaker": r.get("speaker", ""), "line": r.get("line", "")}
    keep = ("id", "type", "enter_when", "done_when", "next", "target", "choice_options", "branches", "sets", "resume",
            "skippable", "max_min", "dialog_key", "analytics_event")
    return {"source": os.path.relpath(src, d) if d and os.path.abspath(src).startswith(os.path.abspath(d)) else
            ("templates/onboarding" if src == tpl else src),
            "steps": [{k: r.get(k, "") for k in keep} for r in steps],
            "rules": [{k: r.get(k, "") for k in ("feature", "condition", "ui_before", "hint_text_key", "unlock_notice_key",
                                               "story_reason")} for r in _rows(os.path.join(src, "UnlockRules.csv")) or []],
            "dialog": dialog}


def render(data, title, flow=None):
    tpl = open(TEMPLATE, encoding="utf-8").read()

    def js(o):
        return json.dumps(o, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    import html as _h
    return (tpl.replace("__PG_TITLE__", _h.escape(title))
               .replace("__PG_DATA__", js(data))
               .replace("__PG_FLOW__", js(flow)))


def main():
    ap = argparse.ArgumentParser(description="Trang playground HTML một file cho bản thiết kế idle hiện tại")
    ap.add_argument("--design", help="thư mục thiết kế $D (mặc định design/.current)")
    ap.add_argument("--config", help="sim_config.yaml (mặc định $D/steps/10_sim/sim_config.yaml hoặc mẫu của kiểu game)")
    ap.add_argument("--model", help="model.py (mặc định $D/steps/10_sim/model.py hoặc model của kiểu game)")
    ap.add_argument("--ref", help="thư mục/zip bộ tham chiếu; mặc định theo IDLE_REF hoặc design/.ref")
    ap.add_argument("--genre", help="chế độ mẫu: dùng mẫu sim_config + model của kiểu game này")
    ap.add_argument("-o", "--output")
    ap.add_argument("--positions", type=int, default=400, help="số vị trí tính sẵn (mặc định 400)")
    ap.add_argument("--levels", type=int, default=400, help="số cấp nâng cấp tính sẵn (mặc định 400)")
    ap.add_argument("--title", default="Playground")
    ap.add_argument("--flow", default="auto",
                    help="kịch bản tân thủ: auto ($D/steps/11_journey nếu có) | template (mẫu) | none | <thư mục>")
    a = ap.parse_args()
    config, model, base_dir, d, genre = pick_inputs(a)
    data = build_data(config, model, a.ref, base_dir, genre, a.positions, a.levels)
    data["title"] = a.title
    data["design"] = os.path.basename(d) if d else None
    dest = a.output or (os.path.join(d, "steps", "10_sim", "playground.html") if d else "playground.html")
    os.makedirs(os.path.dirname(os.path.abspath(dest)), exist_ok=True)
    with open(dest, "w", encoding="utf-8") as f:
        f.write(render(data, a.title, load_flow(a.flow, d)))
    print(os.path.abspath(dest))


if __name__ == "__main__":
    main()
