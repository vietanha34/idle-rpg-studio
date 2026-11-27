"""Model simulator cho kiểu game "đội anh hùng" (hero_squad): đội tối đa 5 anh hùng tự đánh qua các stage,
sức mạnh đến từ cấp anh hùng (tiêu vàng + kinh nghiệm), sao (gộp bản trùng từ triệu hồi) và độ hiếm.
Thu nhập chính khi vắng mặt là rương AFK theo stage cao nhất. Không có Rebirth; tường stage là điểm kẹt
chính, vượt bằng triệu hồi, lên sao, và rương AFK.

Cùng giao kèo với sim_core.py (new_state, buy, attempt_level, offline, daily, maybe_rebirth, spend_meta,
metrics, milestones). Mọi công thức là hàm nhỏ ở đây, đọc tham số từ khối `squad:` của sim_config
(templates/sim/sim_config_squad.yaml). Hàm cùng tên trong `rules_ref.py` của game (sim_config `rules_ref`), hoặc
`model.rules_ref` của bộ tham chiếu có `genre: hero_squad`, được dùng thay: stage_power, stage_reward,
level_cost, level_cap, hero_power, star_cost, summon_rarity.

Vị trí n = stage (từ 0). Mỗi `chapter_len` stage có một boss (sức mạnh ×boss_mult). Mọi số mặc định là PROPOSED.
"""
import importlib.util
import math
import os
import random

_ext = {}
RARITIES = ("R", "SR", "SSR")


def P(cfg):
    return cfg.get("squad") or {}


def _override(cfg, name):
    if "mod" not in _ext:
        _ext["mod"] = None
        p = cfg.get("rules_ref")
        p = os.path.join(cfg["_base"], p) if p else None
        if not p or not os.path.isfile(p):
            ref = cfg.get("_ref") or {}
            rr = (ref.get("model") or {}).get("rules_ref")
            g = ref.get("genre", "defense_shooter")
            p = os.path.join(ref["_root"], rr) if rr and "hero_squad" in (g if isinstance(g, list) else [g]) else None
        if p and os.path.isfile(p):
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
def _stage_power(cfg, n):
    p = P(cfg)
    boss = p.get("boss_mult", 1.5) if (n + 1) % p.get("chapter_len", 10) == 0 else 1.0
    return p.get("power_base", 100.0) * p.get("power_growth", 1.12) ** n * boss


def _stage_reward(cfg, n):
    """(vàng, kinh nghiệm) khi thắng stage n."""
    p = P(cfg)
    g = p.get("reward_growth", 1.10) ** n
    return p.get("gold_base", 20.0) * g, p.get("xp_base", 15.0) * g


def _level_cost(cfg, lv):
    """(vàng, kinh nghiệm) để lên từ cấp lv lên lv + 1."""
    c = P(cfg).get("level", {})
    g = c.get("cost_growth", 1.13) ** lv
    return c.get("gold_base", 10.0) * g, c.get("xp_base", 8.0) * g


def _level_cap(cfg, stars):
    c = P(cfg).get("level", {})
    return c.get("cap_base", 40) + c.get("cap_per_star", 20) * stars


def _hero_power(cfg, rarity, lv, stars):
    p = P(cfg)
    return (p.get("rarity_power", {}).get(rarity, 1.0) * p.get("hero_base", 30.0)
            * p.get("level", {}).get("power_gain", 1.09) ** lv * p.get("star_mult", 1.5) ** stars)


def _star_cost(cfg, stars):
    """Số bản trùng cần để lên sao kế tiếp."""
    t = P(cfg).get("stars", {}).get("copies", [1, 2, 3, 5, 8])
    return t[stars] if stars < len(t) else math.inf


def _summon_rarity(cfg, roll, pity):
    s = P(cfg).get("summon", {})
    if pity + 1 >= s.get("pity", 30):
        return "SSR"
    acc = 0.0
    for r in RARITIES[::-1]:
        acc += s.get("rates", {"SSR": 2, "SR": 18, "R": 80}).get(r, 0)
        if roll * 100 < acc:
            return r
    return "R"


# ---------- state ----------
def new_state(cfg):
    st = dict(stage=0, best=0, gold=0.0, xp=0.0, gems=0.0, heroes={}, n_summons=0, n_stars=0, pity=0,
              fails_in_row=0, last_clear_s=10.0, overflow=False, rebirth_count=0)
    st["rng"] = random.Random(cfg.get("seed", 1))
    for i, r in enumerate(P(cfg).get("start_heroes", ["R", "R"])):
        st["heroes"][f"{r}{i}"] = {"rarity": r, "lv": 0, "stars": 0, "copies": 0}
    return st


def team(st, cfg):
    hs = sorted(st["heroes"].values(), key=lambda h: F(cfg, "hero_power", h["rarity"], h["lv"], h["stars"]),
                reverse=True)
    return hs[:P(cfg).get("team_size", 5)]


def team_power(st, cfg):
    return sum(F(cfg, "hero_power", h["rarity"], h["lv"], h["stars"]) for h in team(st, cfg))


# ---------- giao kèo sim_core ----------
def attempt_level(st, cfg):
    p = P(cfg)
    tp, sp = team_power(st, cfg), F(cfg, "stage_power", st["stage"])
    if not math.isfinite(tp * sp) or st["overflow"]:
        st["overflow"] = True
        return False, p.get("battle_s", 25)
    ratio = tp / sp
    t = p.get("battle_s", 25) / max(0.5, min(ratio, 3.0))      # mạnh hơn thì đánh nhanh hơn
    if ratio >= 1.0:
        gold, xp = F(cfg, "stage_reward", st["stage"])
        st["gold"] += gold
        st["xp"] += xp
        if st["stage"] >= st["best"]:                      # lần đầu qua stage: thưởng ngọc
            st["gems"] += p.get("first_clear_gems", 20) * (3 if (st["stage"] + 1) % p.get("chapter_len", 10) == 0 else 1)
        st["stage"] += 1
        st["best"] = max(st["best"], st["stage"])
        st["fails_in_row"] = 0
        st["last_clear_s"] = t
        return True, t + p.get("stage_delay_s", 2.0)
    st["fails_in_row"] += 1
    # thua: đánh lại stage trước để kiếm vàng (farm), lần sau thử lại
    if st["stage"] > 0:
        gold, xp = F(cfg, "stage_reward", st["stage"] - 1)
        st["gold"] += gold * p.get("farm_share", 0.5)
        st["xp"] += xp * p.get("farm_share", 0.5)
    return False, t


def buy(st, cfg):
    """Lên cấp anh hùng trong đội: luôn chọn anh hùng có (Δ sức mạnh / vàng) lớn nhất còn trả được."""
    out = []
    for _ in range(5000):
        best = None
        for h in team(st, cfg):
            if h["lv"] >= F(cfg, "level_cap", h["stars"]):
                continue
            g, x = F(cfg, "level_cost", h["lv"])
            if st["gold"] < g or st["xp"] < x:
                continue
            gain = (F(cfg, "hero_power", h["rarity"], h["lv"] + 1, h["stars"])
                    - F(cfg, "hero_power", h["rarity"], h["lv"], h["stars"])) / g
            if best is None or gain > best[0]:
                best = (gain, h, g, x)
        if not best:
            break
        _, h, g, x = best
        st["gold"] -= g
        st["xp"] -= x
        h["lv"] += 1
        out.append("level+1")
    return out


def spend_meta(st, cfg):
    s = P(cfg).get("summon", {})
    pool = s.get("pool", {"R": 12, "SR": 10, "SSR": 6})
    out = []
    cost = s.get("cost_gems", 300)
    while st["gems"] >= cost:
        st["gems"] -= cost
        r = F(cfg, "summon_rarity", st["rng"].random(), st["pity"])
        st["pity"] = 0 if r == "SSR" else st["pity"] + 1
        key = f"{r}{st['rng'].randrange(pool.get(r, 1))}"
        if key in st["heroes"]:
            st["heroes"][key]["copies"] += 1
        else:   # anh hùng mới nhận cấp của anh hùng yếu nhất trong đội (đồng bộ cấp), để không phải luyện lại từ 0
            lv = min(h["lv"] for h in team(st, cfg)) if P(cfg).get("level_sync", True) else 0
            st["heroes"][key] = {"rarity": r, "lv": min(lv, F(cfg, "level_cap", 0)), "stars": 0, "copies": 0}
        st["n_summons"] += 1
        out.append(f"summon {r}")
    for k, h in st["heroes"].items():
        while h["copies"] >= F(cfg, "star_cost", h["stars"]):
            h["copies"] -= F(cfg, "star_cost", h["stars"])
            h["stars"] += 1
            st["n_stars"] += 1
            out.append(f"star {k}->{h['stars']}")
    return out


def maybe_rebirth(st, cfg):
    return False


def offline(st, cfg, seconds):
    """Rương AFK: vàng/kinh nghiệm theo stage cao nhất, tối đa afk_cap_h giờ."""
    a = P(cfg).get("afk", {})
    if seconds <= 0 or st["overflow"]:
        return
    t = min(seconds, a.get("cap_h", 12) * 3600)
    gold, xp = F(cfg, "stage_reward", max(0, st["best"] - 1))
    per_s = 1.0 / a.get("clear_equiv_s", 60)            # rương = 1 lần thắng mỗi clear_equiv_s giây
    st["gold"] += gold * per_s * t
    st["xp"] += xp * per_s * t
    st["gems"] += a.get("gems_per_h", 10) * t / 3600


def daily(st, cfg, day):
    cyc = cfg.get("daily_hard", [70, 200, 400, 600, 800, 1000, 1500])
    st["gems"] += cyc[day % len(cyc)] + st["profile"].get("hard_per_day", 0)


def metrics(st, cfg=None):
    cfg = cfg or {}
    t = team(st, cfg) if cfg else []
    return {"best_n": st["best"], "n": st["stage"], "rebirths": 0, "heroes": len(st["heroes"]),
            "team_lv": round(sum(h["lv"] for h in t) / max(1, len(t)), 1),
            "team_stars": sum(h["stars"] for h in t), "ssr": sum(h["rarity"] == "SSR" for h in st["heroes"].values()),
            "summons": st["n_summons"], "power": f"{team_power(st, cfg):.3g}" if cfg else "",
            "gems": round(st["gems"]), "overflow": int(bool(st["overflow"]))}


def milestones(st, cfg):
    m = {"first_purchase": any(h["lv"] > 0 for h in st["heroes"].values()),
         "first_summon": st["n_summons"] > 0, "first_star": st["n_stars"] > 0,
         "team_full": len(st["heroes"]) >= P(cfg).get("team_size", 5),
         "first_ssr": any(h["rarity"] == "SSR" for h in st["heroes"].values())}
    for s in (10, 20, 50, 100, 150, 200, 300):
        m[f"stage_{s}"] = st["best"] >= s
    return m
