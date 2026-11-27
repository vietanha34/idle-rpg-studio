"""Model mặc định cho sim_core: game bắn tự động có ba nâng cấp (sức mạnh, tốc bắn, thu nhập),
rút và gộp vũ khí, Rebirth lấy tiền Rebirth mua nâng cấp vĩnh viễn, thu nhập offline.

Mọi công thức gọi `rules_ref.py` của game ($D/steps/06_formulas/, do skill 06 viết). Chưa có thì dùng
`model.rules_ref` của bộ tham chiếu ($REF/ref.yaml) cùng kiểu game, không có bộ đó thì của bộ khởi đầu
(starter/defense_shooter/, số PROPOSED). Bảng vũ khí và wave lấy từ CSV của game; thiếu thì dùng
`tables.weapon` / `tables.wave` của bộ đó (đổi tên cột theo `columns` trong ref.yaml).

Giao kèo với rules_ref.py (tên chuẩn; bộ tham chiếu đổi tên qua `model.api` và `model.state_keys`):
  new_state() -> dict có stage, level, stage_value_max, rebirth_stage_value_max, rebirth_count,
                 money, <hard>, <rebirth_cur>, inventory, collected, upgrades{Power, AtkSpeed, Money}
  sig, levels_of, stage_health, boss_health, stage_money, on_win, on_fail, STAGE_CLEAR_DELAY,
  buy_all_affordable, draw, merge, grade_of, draw_cost, rebirth_price, rebirth_value, rebirth_gain,
  do_rebirth, is_open, open_value, CONTENTS_OPEN, offline_time_per_clear, offline_run
  Tuỳ chọn: FAIL_MONEY_SHARE (0..1, mặc định 0): phần tiền của level nhận theo HP đã hạ khi thua.

Chỗ còn xấp xỉ được đánh dấu [I] (suy luận) hoặc PROPOSED: skill 10 kiểm từng chỗ, thay bằng công thức
của game, ghi D-entry trong decisions.md.

cfg (yaml, xem templates/sim/sim_config.yaml): rules_ref, tables, power_curve, speed_curve, cooldown_clamp,
max_units, max_grade, seed, draw_cost, boss_clear_hard, daily_hard, rebirth_after_fails, rebirth_min_gain,
window_scale. sim_core đặt cfg["_ref"] (bản kê bộ tham chiếu, có thể rỗng).
"""
import csv
import importlib.util
import math
import os
import random
import sys

_rr = None
_warned = set()


def _warn(msg):
    if msg not in _warned:
        _warned.add(msg)
        print("[sim] " + msg, file=sys.stderr)


def _ref(cfg, *keys):
    cur = cfg.get("_ref") or {}
    for k in keys:
        if not isinstance(cur, dict) or k not in cur:
            return None
        cur = cur[k]
    return cur


def _ref_path(cfg, *keys):
    v = _ref(cfg, *keys)
    return os.path.join(cfg["_ref"]["_root"], v) if isinstance(v, str) else None


class _Rules:
    """Bọc rules_ref.py: đổi tên hàm/hằng chuẩn sang tên trong module theo `model.api`."""

    def __init__(self, mod, api):
        self._m, self._api = mod, api or {}

    def __getattr__(self, name):
        return getattr(self._m, self._api.get(name, name))


def rr(cfg):
    global _rr
    if _rr is None:
        p = cfg.get("rules_ref")
        p = os.path.join(cfg["_base"], p) if p else None
        if not p or not os.path.isfile(p):      # game chưa có bản riêng: bộ tham chiếu hoặc starter
            if p:
                _warn(f"chưa có {p}; dùng rules_ref của {(cfg.get('_ref') or {}).get('name', 'bộ tham chiếu')}")
            p = _ref_path(cfg, "model", "rules_ref")
        if not p or not os.path.isfile(p):
            raise SystemExit("Không có rules_ref.py: đặt `rules_ref` trong sim_config.yaml (bản của game, skill 06) "
                             "hoặc trỏ bộ tham chiếu có model.rules_ref (scripts/ref.py set).")
        spec = importlib.util.spec_from_file_location("rules_ref", p)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        _rr = _Rules(mod, _ref(cfg, "model", "api"))
    return _rr


def K(cfg, key):
    """Khóa state chuẩn (hard, rebirth_cur) -> khóa thật trong rules_ref.new_state()."""
    return (_ref(cfg, "model", "state_keys") or {}).get(key, key)


def _table(cfg, key):
    """CSV của game nếu cfg.tables có; không thì bảng của bộ tham chiếu. Trả về (rows, bảng đổi tên cột)."""
    p = (cfg.get("tables") or {}).get(key)
    cols = {}
    if p:
        p = os.path.join(cfg["_base"], p)
    if not p or not os.path.isfile(p):          # game chưa có bảng: bộ tham chiếu hoặc starter
        if p:
            _warn(f"chưa có {p}; dùng tables.{key} của {(cfg.get('_ref') or {}).get('name', 'bộ tham chiếu')}")
        p = _ref_path(cfg, "tables", key)
        cols = _ref(cfg, "columns", key) or {}
    if not p or not os.path.isfile(p):
        raise SystemExit(f"Không có bảng `{key}`: đặt tables.{key} trong sim_config.yaml hoặc dùng bộ tham chiếu có tables.{key}.")
    with open(p, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f)), cols


def _num(row, cols, name):
    for n in (name, cols.get(name), "_" + name):
        if n and n in row and row[n] not in ("", None):
            return float(row[n])
    raise KeyError(name)


def new_state(cfg):
    r = rr(cfg)
    st = r.new_state()
    rows, wc = _table(cfg, "weapon")
    st["weapons"] = {int(_num(w, wc, "id")): {"dmg": _num(w, wc, "atk_damage"),
                                               "interval": _num(w, wc, "atk_speed")} for w in rows}
    st["wave"], st["_wave_cols"] = _table(cfg, "wave")
    st["rebirth_lv"] = {"Damage": 0, "Money": 0, "Unit": 0}
    first = min(st["weapons"])
    st["inventory"][0] = first                  # khởi đầu với một vũ khí bậc thấp nhất
    st["collected"].add(first)
    st["rng"] = random.Random(cfg.get("seed", 1))
    st["fails_in_row"] = 0
    st["bosses_cleared"] = set()
    st["last_clear_s"] = 10.0
    st["n_draws"] = st["n_merges"] = 0
    return st


# ---------- sức mạnh ----------
_curve = {}


def curve(cfg, lv):
    """Giá trị nâng cấp sức mạnh: v[0] = base, v[n] = sig(v[n-1]·mult, digits). Cache để sim nhanh."""
    pc = cfg.get("power_curve", {})
    vals = _curve.setdefault("v", [float(pc.get("base", 100.0))])
    while len(vals) <= lv:
        vals.append(rr(cfg).sig(vals[-1] * pc.get("mult", 1.08), pc.get("digits", 3)))
    return vals[lv]


def atk_speed_pct(cfg, lv):
    """% tốc bắn: base + per_lv·min(lv, cap_lv) + round(after·(lv − cap_lv)) khi lv > cap_lv."""
    sc = cfg.get("speed_curve", {})
    base, per, cap, after = sc.get("base", 100), sc.get("per_lv", 8), sc.get("cap_lv", 75), sc.get("after", 1.6)
    return base + per * min(lv, cap) + (round(after * (lv - cap)) if lv > cap else 0)


def units(st, cfg):
    return 1 + min(st["rebirth_lv"]["Unit"], cfg.get("max_units", 10) - 1)


def equipped(st, cfg):
    guns = [g for g in st["inventory"] if g is not None]
    guns.sort(key=lambda g: st["weapons"][g]["dmg"] / st["weapons"][g]["interval"], reverse=True)
    return guns[:units(st, cfg)]


def dps(st, cfg):
    r = rr(cfg)
    power = curve(cfg, st["upgrades"]["Power"]) / 100
    dmg_bonus = 1 + r.rebirth_value("Damage", st["rebirth_lv"]["Damage"]) / 100
    spd = atk_speed_pct(cfg, st["upgrades"]["AtkSpeed"]) / 100
    lo, hi = cfg.get("cooldown_clamp", [0.05, 2.0])
    total = 0.0
    for g in equipped(st, cfg):
        w = st["weapons"][g]
        cd = min(hi, max(lo, w["interval"] / spd))
        total += w["dmg"] * power * dmg_bonus / cd
    return total


def money_mult(st, cfg):
    r = rr(cfg)
    return curve(cfg, st["upgrades"]["Money"]) / 100 * (1 + r.rebirth_value("Money", st["rebirth_lv"]["Money"]) / 100)


# ---------- level ----------
def wave_row(st):
    rows, wc = st["wave"], st["_wave_cols"]
    s, l = st["stage"] + 1, st["level"] + 1
    for w in rows:
        if int(_num(w, wc, "stage")) == s and int(_num(w, wc, "level")) == l:
            return w
    return rows[-1]  # [I] ngoài bảng: dùng dòng cuối


def level_numbers(st, cfg):
    r = rr(cfg)
    w, wc = wave_row(st), st["_wave_cols"]
    count = _num(w, wc, "wave_count") * _num(w, wc, "enemy_count")
    hp = r.stage_health(st["stage"]) * _num(w, wc, "enemy_hp_mul") / 100 * count          # [I] trọng số theo cỡ địch
    if _num(w, wc, "boss_hp_mul") != 100 or st["level"] == r.levels_of(st["stage"]) - 1:
        hp += r.boss_health(st["stage"])
    money = r.stage_money(st["stage"]) * _num(w, wc, "enemy_money_mul") / 100 * count      # [I]
    window = _num(w, wc, "wave_count") * _num(w, wc, "wave_duration") / 100 \
        * cfg.get("window_scale", 1.0)  # PROPOSED: thời gian chịu được mỗi level
    return hp, money, window


def attempt_level(st, cfg):
    r = rr(cfg)
    hp, money, window = level_numbers(st, cfg)
    d = dps(st, cfg)
    if st.get("overflow") or not math.isfinite(hp * money):
        st["overflow"] = True
        return False, window
    t_clear = hp / d if d > 0 else math.inf
    if t_clear <= window:
        st["money"] += money * money_mult(st, cfg)
        last = st["level"] == r.levels_of(st["stage"]) - 1
        if last and st["stage"] not in st["bosses_cleared"]:
            st["bosses_cleared"].add(st["stage"])
            st[K(cfg, "hard")] += cfg.get("boss_clear_hard", 150)
        r.on_win(st)
        st["fails_in_row"] = 0
        st["last_clear_s"] = t_clear
        return True, t_clear + r.STAGE_CLEAR_DELAY
    share = getattr(r, "FAIL_MONEY_SHARE", 0.0)   # rules_ref có thể cho tiền theo phần HP đã hạ khi thua
    if share and math.isfinite(t_clear):
        st["money"] += money * money_mult(st, cfg) * share * min(1.0, window / t_clear)
    r.on_fail(st)
    st["fails_in_row"] += 1
    return False, window


# ---------- mua ----------
def buy(st, cfg):
    before = dict(st["upgrades"])
    try:
        rr(cfg).buy_all_affordable(st)
    except OverflowError:
        # float của Python tràn quanh 1e308; game dùng kiểu số lớn. Sim dừng mua ở đây và ghi cờ.
        st["overflow"] = True
    return [f"{k}->{v}" for k, v in st["upgrades"].items() if v != before[k]]


def spend_meta(st, cfg):
    r = rr(cfg)
    hard, reb = K(cfg, "hard"), K(cfg, "rebirth_cur")
    out = []
    while st[hard] >= cfg.get("draw_cost", r.draw_cost):
        g = r.draw(st, st["rng"])
        if g is None:
            break
        st["n_draws"] += 1
        out.append(f"draw grade{r.grade_of(g)}")
    merged = True
    while merged:
        merged = False
        by_grade = {}
        for i, g in enumerate(st["inventory"]):
            if g is not None:
                by_grade.setdefault(r.grade_of(g), []).append(i)
        for grade in sorted(by_grade):
            slots = by_grade[grade]
            if len(slots) >= 2 and grade < cfg.get("max_grade", 12):
                res = r.merge(st, slots[0], slots[1], st["rng"])
                if res is not None:
                    st["n_merges"] += 1
                    out.append(f"merge->grade{r.grade_of(res)}")
                    merged = True
                    break
    max_unit_lv = cfg.get("max_units", 10) - 1
    while True:  # tiền Rebirth: mua món rẻ nhất
        opts = [(r.rebirth_price(k, st["rebirth_lv"][k]), k) for k in ("Unit", "Damage", "Money")
                if not (k == "Unit" and st["rebirth_lv"]["Unit"] >= max_unit_lv)]
        price, k = min(opts)
        if st[reb] < price:
            break
        st[reb] -= price
        st["rebirth_lv"][k] += 1
        out.append(f"rebirth_{k}->{st['rebirth_lv'][k]}")
    return out


def maybe_rebirth(st, cfg):
    r = rr(cfg)
    if not r.is_open("Rebirth", st) or st["fails_in_row"] < cfg.get("rebirth_after_fails", 3):
        return False
    base = r.rebirth_gain(st["rebirth_stage_value_max"])
    mult = st["profile"].get("rebirth_mult", 1)  # gói IAP nhân phần thưởng Rebirth
    if base * mult < cfg.get("rebirth_min_gain", 10):
        return False
    r.do_rebirth(st)                            # cộng base
    st[K(cfg, "rebirth_cur")] += base * (mult - 1)
    st["fails_in_row"] = 0
    return True


def offline(st, cfg, seconds):
    r = rr(cfg)
    if seconds <= 0 or st.get("overflow"):
        return
    tpc = r.offline_time_per_clear(st["last_clear_s"], 0)
    _, money, _ = level_numbers(st, cfg)
    r.offline_run(st, seconds, tpc, money * money_mult(st, cfg))


def daily(st, cfg, day):
    cyc = cfg.get("daily_hard", [70, 200, 400, 600, 800, 1000, 1500])
    st[K(cfg, "hard")] += cyc[day % len(cyc)] + st["profile"].get("hard_per_day", 0)


def metrics(st, cfg=None):
    cfg = cfg or {}
    return {"best_n": st["stage_value_max"], "n": st["stage"] * 10 + st["level"],
            "rebirths": st["rebirth_count"], "units": units(st, cfg),
            "power_lv": st["upgrades"]["Power"], "speed_lv": st["upgrades"]["AtkSpeed"],
            "money_lv": st["upgrades"]["Money"], "draws": st["n_draws"], "merges": st["n_merges"],
            "top_grade": max((_rr.grade_of(g) for g in st["inventory"] if g is not None), default=0),
            "hard": round(st[K(cfg, "hard")]), "rebirth_cur": round(st[K(cfg, "rebirth_cur")], 1),
            "overflow": int(bool(st.get("overflow")))}


def milestones(st, cfg):
    r = rr(cfg)
    m = {"first_purchase": any(v > 0 for v in st["upgrades"].values()),
         "first_draw": st["n_draws"] > 0, "first_merge": st["n_merges"] > 0,
         "first_rebirth": st["rebirth_count"] > 0}
    for feat in r.CONTENTS_OPEN:
        m[f"open_{feat}"] = r.is_open(feat, st) if feat in ("Rebirth",) else \
            st["stage_value_max"] >= r.open_value(feat)
    for s in (2, 5, 10, 15, 20, 30, 40):
        m[f"stage_{s}"] = st["stage_value_max"] >= (s - 1) * 10
    return m
