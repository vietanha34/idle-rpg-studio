"""Model simulator cho kiểu game "cạn tài nguyên" (chặt cây, đào mỏ): khai thác hết các nút của một khu
rồi sang khu mới khó hơn, giá trị hơn. Không có thua. Có thợ/máy, dụng cụ rút và gộp, ba nâng cấp
(sức khai thác, tốc độ, giá trị), chuỗi chế biến tuỳ chọn, Rebirth, offline.

Cùng giao kèo với sim_core.py (new_state, buy, attempt_level, offline, daily, maybe_rebirth, spend_meta,
metrics, milestones). Mọi công thức là hàm nhỏ trong file này đọc tham số từ khối `depletion:` của
sim_config (templates/sim/sim_config_depletion.yaml). Skill 06/10 thay tham số bằng số của game; muốn
dùng công thức riêng thì đặt `rules_ref` trong sim_config: hàm cùng tên trong rules_ref.py (nếu có) được
dùng thay hàm ở đây; không đặt thì lấy `model.rules_ref` của bộ tham chiếu có `genre: resource_depletion` (node_hp, node_value, upgrade_cost, upgrade_value, worker_cost, rebirth_gain,
rebirth_price, rebirth_value, tool_mult, chain_rate).

Vị trí: n = zone · nodes_per_zone + node (zone, node từ 0). Tham số mặc định là giá trị khởi điểm PROPOSED.
"""
import importlib.util
import math
import os
import random

_ext = {}


def P(cfg):
    return cfg.get("depletion") or {}


def _override(cfg, name):
    """Hàm `name` trong rules_ref.py của game nếu cfg có rules_ref và module có hàm đó."""
    if "mod" not in _ext:
        _ext["mod"] = None
        p = cfg.get("rules_ref")
        if p:
            p = os.path.join(cfg["_base"], p)
        else:  # không có bản của game: dùng model.rules_ref của bộ tham chiếu nếu bộ cùng kiểu game
            ref = cfg.get("_ref") or {}
            rr = (ref.get("model") or {}).get("rules_ref")
            g = ref.get("genre", "defense_shooter")
            if rr and "resource_depletion" in (g if isinstance(g, list) else [g]):
                p = os.path.join(ref["_root"], rr)
        if p:
            if os.path.isfile(p):
                spec = importlib.util.spec_from_file_location("rules_ref", p)
                m = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(m)
                _ext["mod"] = m
    m = _ext["mod"]
    return getattr(m, name, None) if m else None


def F(cfg, name, *args):
    fn = _override(cfg, name)
    return fn(*args) if fn else globals()["_" + name](cfg, *args)


# ---------- công thức mặc định (PROPOSED) ----------
def _node_hp(cfg, zone, node):
    p = P(cfg)
    return p.get("hp_base", 10.0) * p.get("zone_hp_mult", 3.0) ** zone * p.get("node_hp_growth", 1.06) ** node


def _node_value(cfg, zone):
    """Tài nguyên nhận được trên mỗi đơn vị độ bền."""
    p = P(cfg)
    return p.get("value_base", 1.0) * p.get("zone_value_mult", 2.4) ** zone


def _upgrade_cost(cfg, kind, lv):
    u = P(cfg).get("upgrades", {}).get(kind, {})
    return u.get("cost_base", 10.0) * u.get("cost_growth", 1.16) ** lv


def _upgrade_value(cfg, kind, lv):
    """Hệ số nhân của nâng cấp: gain^lv, nhân thêm milestone_mult mỗi milestone_every cấp."""
    u = P(cfg).get("upgrades", {}).get(kind, {})
    if kind == "Speed":
        return min(u.get("cap", 4.0), 1.0 + u.get("per_lv", 0.02) * lv)
    every = u.get("milestone_every", 25)
    return u.get("gain", 1.10) ** lv * u.get("milestone_mult", 2.0) ** (lv // every if every else 0)


def _worker_cost(cfg, n_owned):
    w = P(cfg).get("workers", {})
    return w.get("cost_base", 50.0) * w.get("cost_growth", 4.0) ** (n_owned - 1)


def _tool_mult(cfg, grade):
    return P(cfg).get("tools", {}).get("grade_mult", 1.6) ** grade


def _chain_rate(cfg, stage, lv):
    """Sức xử lý (tài nguyên/giây) của khâu chế biến hoặc bán ở cấp lv."""
    c = P(cfg).get("chain", {})
    return c.get("rate_base", 5.0) * c.get("rate_gain", 1.12) ** lv


def _rebirth_gain(cfg, best_n):
    r = P(cfg).get("rebirth", {})
    zones = best_n / P(cfg).get("nodes_per_zone", 20)
    return math.floor(r.get("gain_base", 1.0) * r.get("gain_mult", 1.8) ** zones)


def _rebirth_price(cfg, track, lv):
    r = P(cfg).get("rebirth", {})
    return r.get("price_base", 1.0) * r.get("price_growth", 1.5) ** lv


def _rebirth_value(cfg, track, lv):
    """Hệ số nhân vĩnh viễn của tuyến Rebirth."""
    return (1 + P(cfg).get("rebirth", {}).get("value_per_lv", 0.25)) ** lv


# ---------- state ----------
UPG = ("Power", "Speed", "Income")


def new_state(cfg):
    p = P(cfg)
    st = dict(zone=0, node=0, stage_value_max=0, rebirth_count=0, money=0.0, hard=0.0, rebirth_cur=0.0,
              upgrades={k: 0 for k in UPG}, workers=1, tools=[0], chain={"process": 0, "sell": 0},
              rebirth_lv={"Power": 0, "Income": 0}, stock=0.0, n_draws=0, n_merges=0,
              since_advance=0.0, overflow=False, zones_cleared=set())
    st["hp_left"] = F(cfg, "node_hp", 0, 0)
    st["rng"] = random.Random(cfg.get("seed", 1))
    st["_npz"] = p.get("nodes_per_zone", 20)
    return st


def pos(st):
    return st["zone"] * st["_npz"] + st["node"]


def dps(st, cfg):
    tools = sorted(st["tools"], reverse=True)[:st["workers"]]
    base = P(cfg).get("chop_base", 1.0)
    per_worker = sum(F(cfg, "tool_mult", g) for g in tools) + max(0, st["workers"] - len(tools))
    return (base * per_worker * F(cfg, "upgrade_value", "Power", st["upgrades"]["Power"])
            * F(cfg, "upgrade_value", "Speed", st["upgrades"]["Speed"])
            * F(cfg, "rebirth_value", "Power", st["rebirth_lv"]["Power"]))


def price_mult(st, cfg):
    return (F(cfg, "upgrade_value", "Income", st["upgrades"]["Income"])
            * F(cfg, "rebirth_value", "Income", st["rebirth_lv"]["Income"]))


def _earn(st, cfg, chopped_hp, seconds):
    """Đổi độ bền đã khai thác thành tiền; qua chuỗi chế biến nếu bật."""
    raw = chopped_hp * F(cfg, "node_value", st["zone"])
    if P(cfg).get("chain", {}).get("enabled"):
        st["stock"] += raw
        cap = min(F(cfg, "chain_rate", "process", st["chain"]["process"]),
                  F(cfg, "chain_rate", "sell", st["chain"]["sell"])) * seconds * F(cfg, "node_value", st["zone"])
        sold = min(st["stock"], cap)
        st["stock"] -= sold
        raw = sold
    st["money"] += raw * price_mult(st, cfg)


# ---------- giao kèo sim_core ----------
def attempt_level(st, cfg):
    """Khai thác nút hiện tại tối đa `step_s` giây. Luôn 'thắng'; trả (đã hết nút?, giây)."""
    d = dps(st, cfg)
    step = P(cfg).get("step_s", 30.0)
    if not math.isfinite(d * st["hp_left"]) or st["overflow"]:
        st["overflow"] = True
        return False, step
    t = st["hp_left"] / d
    if t > step:
        st["hp_left"] -= d * step
        _earn(st, cfg, d * step, step)
        st["since_advance"] += step
        return False, step
    _earn(st, cfg, st["hp_left"], t)
    st["node"] += 1
    if st["node"] >= st["_npz"]:
        if st["zone"] not in st["zones_cleared"]:           # tiền cứng chỉ lần đầu hết khu
            st["zones_cleared"].add(st["zone"])
            st["hard"] += P(cfg).get("zone_clear_hard", 100)
        st["zone"], st["node"] = st["zone"] + 1, 0
    st["stage_value_max"] = max(st["stage_value_max"], pos(st))
    st["hp_left"] = F(cfg, "node_hp", st["zone"], st["node"])
    st["since_advance"] = 0.0
    return True, t + P(cfg).get("node_delay_s", 0.5)


def buy(st, cfg):
    """Mua tham lam: món rẻ nhất trong ba nâng cấp, thợ, khâu chuỗi, cho tới khi hết tiền."""
    out = []
    w = P(cfg).get("workers", {})
    chain_on = P(cfg).get("chain", {}).get("enabled")
    for _ in range(10000):
        opts = [(F(cfg, "upgrade_cost", k, st["upgrades"][k]), "u", k) for k in UPG
                if not (k == "Speed" and F(cfg, "upgrade_value", "Speed", st["upgrades"]["Speed"]) >=
                        P(cfg).get("upgrades", {}).get("Speed", {}).get("cap", 4.0))]
        if st["workers"] < w.get("max", 10):
            opts.append((F(cfg, "worker_cost", st["workers"]), "w", "worker"))
        if chain_on:
            for k in ("process", "sell"):
                opts.append((F(cfg, "upgrade_cost", "Chain", st["chain"][k]), "c", k))
        price, typ, k = min(opts)
        if not math.isfinite(price) or st["money"] < price:
            break
        st["money"] -= price
        if typ == "u":
            st["upgrades"][k] += 1
        elif typ == "w":
            st["workers"] += 1
        else:
            st["chain"][k] += 1
        out.append(f"{k}+1")
    return out


def spend_meta(st, cfg):
    t = P(cfg).get("tools", {})
    out = []
    if t.get("enabled", True):
        cost = cfg.get("draw_cost", 100)
        while st["hard"] >= cost and len(st["tools"]) < t.get("inventory", 30):
            st["hard"] -= cost
            st["tools"].append(0 if st["rng"].random() < t.get("draw_grade0_pct", 80) / 100 else 1)
            st["n_draws"] += 1
            out.append("draw")
        changed = True
        while changed:
            changed = False
            for g in sorted(set(st["tools"])):
                if st["tools"].count(g) >= 2 and g < t.get("max_grade", 12):
                    st["tools"].remove(g); st["tools"].remove(g); st["tools"].append(g + 1)
                    st["n_merges"] += 1
                    out.append(f"merge->grade{g + 1}")
                    changed = True
                    break
    while True:
        price, k = min((F(cfg, "rebirth_price", k, st["rebirth_lv"][k]), k) for k in st["rebirth_lv"])
        if st["rebirth_cur"] < price:
            break
        st["rebirth_cur"] -= price
        st["rebirth_lv"][k] += 1
        out.append(f"rebirth_{k}->{st['rebirth_lv'][k]}")
    return out


def maybe_rebirth(st, cfg):
    r = P(cfg).get("rebirth", {})
    if st["zone"] < r.get("open_zone", 2):
        return False
    gain = F(cfg, "rebirth_gain", st["stage_value_max"]) * st["profile"].get("rebirth_mult", 1)
    held = st["rebirth_cur"] + sum(F(cfg, "rebirth_price", k, lv) for k, v in st["rebirth_lv"].items() for lv in range(v))
    if gain < max(cfg.get("rebirth_min_gain", 1), r.get("k_ratio", 1.0) * held):
        return False
    if st["since_advance"] < r.get("stall_s", 120):
        return False
    st.update(zone=0, node=0, money=0.0, stock=0.0, workers=1, since_advance=0.0,
              upgrades={k: 0 for k in UPG}, chain={"process": 0, "sell": 0},
              rebirth_count=st["rebirth_count"] + 1, rebirth_cur=st["rebirth_cur"] + gain)
    st["hp_left"] = F(cfg, "node_hp", 0, 0)
    return True


def offline(st, cfg, seconds):
    o = P(cfg).get("offline", {})
    if seconds <= 0 or st["overflow"]:
        return
    t = min(seconds, o.get("cap_h", 8) * 3600)
    chopped = dps(st, cfg) * o.get("efficiency", 0.5) * t
    if o.get("progress", False):            # mặc định: offline chỉ ra tiền, không tiến khu
        st["hp_left"] = max(st["hp_left"] - chopped, 1e-9)
    _earn(st, cfg, chopped, t)


def daily(st, cfg, day):
    cyc = cfg.get("daily_hard", [70, 200, 400, 600, 800, 1000, 1500])
    st["hard"] += cyc[day % len(cyc)] + st["profile"].get("hard_per_day", 0)


def metrics(st, cfg=None):
    cfg = cfg or {}
    return {"best_n": st["stage_value_max"], "n": pos(st), "zone": st["zone"], "rebirths": st["rebirth_count"],
            "power_lv": st["upgrades"]["Power"], "speed_lv": st["upgrades"]["Speed"],
            "income_lv": st["upgrades"]["Income"], "workers": st["workers"],
            "top_grade": max(st["tools"], default=0), "draws": st["n_draws"], "merges": st["n_merges"],
            "dps": f"{dps(st, cfg):.3g}" if cfg else "", "hard": round(st["hard"]),
            "rebirth_cur": round(st["rebirth_cur"], 1), "overflow": int(bool(st["overflow"]))}


def milestones(st, cfg):
    npz = st["_npz"]
    m = {"first_purchase": any(v > 0 for v in st["upgrades"].values()) or st["workers"] > 1,
         "first_draw": st["n_draws"] > 0, "first_merge": st["n_merges"] > 0,
         "first_rebirth": st["rebirth_count"] > 0,
         "open_Rebirth": st["stage_value_max"] >= P(cfg).get("rebirth", {}).get("open_zone", 2) * npz}
    for z in (2, 3, 5, 10, 15, 20, 30):
        m[f"zone_{z}"] = st["stage_value_max"] >= (z - 1) * npz
    return m
