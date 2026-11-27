"""Model khởi đầu (starter) cho kiểu game bắn phòng thủ: dùng khi game chưa có rules_ref.py riêng và
không có bộ tham chiếu cùng kiểu game.

Mọi số là PROPOSED [P]: đường cong idle thông dụng (HP và tiền tăng theo cấp số nhân mỗi stage, giá nâng
cấp tăng theo cấp số nhân, Rebirth nhân hệ số), đã chỉnh để hồ sơ f2p_active chạm các mốc trong
templates/sim/sim_config.yaml (mua đầu khoảng 10 s, mở Rebirth ở stage 13 sau khoảng 20 phút, Rebirth đầu khoảng 1,5 giờ, tới khoảng stage 60 sau 30 ngày).
Không lấy từ game nào. Skill 06 chép file này thành $D/steps/06_formulas/rules_ref.py rồi thay số bằng số
của game; skill 10 kiểm lại bằng simulator.

Giao kèo với scripts/default_model.py (tên chuẩn, đọc docstring file đó). Chạy file này để kiểm cases.json:
    python3 rules_ref.py            -> in PASS/FAIL từng ca, thoát 1 nếu có ca FAIL
"""
import json
import math
import os

# ---------- hằng (PROPOSED) ----------
LEVELS_PER_STAGE = 5
FIRST_STAGE_LEVELS = 3          # stage 1 ngắn để người mới qua nhanh
HP_BASE = 1.5                   # HP một địch ở stage 1
HP_GROWTH = 3.09                # HP ×3,09 mỗi stage (tường)
MONEY_BASE = 1.0                # tiền một địch ở stage 1
MONEY_GROWTH = 2.97             # tiền ×2,97 mỗi stage, chậm hơn HP một chút: mỗi stage cần thêm nâng cấp
BOSS_MULT = 12.0                # boss = 12 địch thường của stage
STAGE_CLEAR_DELAY = 1.5         # giây chuyển level
FAIL_RETREAT_LEVELS = 1         # thua thì lùi 1 level
FAIL_MONEY_SHARE = 1.0          # thua vẫn nhận tiền của địch đã hạ (theo phần HP)

UPGRADES = ("Power", "AtkSpeed", "Money")
UPGRADE_BASE = {"Power": 24.0, "AtkSpeed": 38.0, "Money": 29.0}
UPGRADE_GROWTH = {"Power": 1.25, "AtkSpeed": 1.32, "Money": 1.27}
UPGRADE_MAX = {"AtkSpeed": 120}  # sau mức này cooldown đã chạm sàn

DRAW_COST = 100                 # tiền cứng mỗi lượt rút
INVENTORY_SIZE = 30
VARIANTS_PER_GRADE = 3          # id = grade · 3 + variant (khớp weapon.csv)
MAX_GRADE = 12
DRAW_GRADE_PCT = {0: 80, 1: 20}  # rút thường ra bậc 0 hoặc 1

REBIRTH_GAIN_FROM = 97          # tiền Rebirth = growth^((vị trí − 97)/10), làm tròn xuống: bằng 1 ở vị trí 97
REBIRTH_GAIN_GROWTH = 1.59      # ×1,59 mỗi stage vượt thêm
REBIRTH_TRACKS = ("Damage", "Money", "Unit")
REBIRTH_PRICE_BASE = {"Damage": 1.0, "Money": 1.0, "Unit": 5.0}
REBIRTH_PRICE_GROWTH = {"Damage": 1.55, "Money": 1.60, "Unit": 2.2}
REBIRTH_VALUE_PCT = {"Damage": 40.0, "Money": 18.0}   # nhân dồn: mỗi cấp ×(1 + pct/100)

CONTENTS_OPEN = {"Rebirth": (13, 1), "Draw": (1, 3)}    # (stage, level) bắt đầu mở, đếm từ 1

OFFLINE_CAP_S = 8 * 3600
OFFLINE_EFFICIENCY = 0.5        # offline ra 50% tiền, không tiến level


# ---------- số học ----------
def sig(x, digits):
    """Làm tròn tới `digits` chữ số có nghĩa (cho đường cong nâng cấp)."""
    if x == 0 or not math.isfinite(x):
        return x
    return round(x, digits - 1 - int(math.floor(math.log10(abs(x)))))


# ---------- stage ----------
def levels_of(stage):
    return FIRST_STAGE_LEVELS if stage == 0 else LEVELS_PER_STAGE


def composite(stage, level):
    """Vị trí n = stage · 10 + level (stage, level đếm từ 0)."""
    return stage * 10 + level


def stage_health(stage):
    return HP_BASE * HP_GROWTH ** stage


def boss_health(stage):
    return stage_health(stage) * BOSS_MULT


def stage_money(stage):
    return MONEY_BASE * MONEY_GROWTH ** stage


def _mark(state):
    n = composite(state["stage"], state["level"])
    state["stage_value_max"] = max(state["stage_value_max"], n)
    state["rebirth_stage_value_max"] = max(state["rebirth_stage_value_max"], n)


def on_win(state):
    state["level"] += 1
    if state["level"] >= levels_of(state["stage"]):
        state["stage"], state["level"] = state["stage"] + 1, 0
    _mark(state)


def on_fail(state):
    """Lùi trong stage hiện tại, không lùi về stage trước: thua ở level đầu stage là gặp tường."""
    state["level"] = max(0, state["level"] - FAIL_RETREAT_LEVELS)


# ---------- mở tính năng ----------
def open_value(name):
    s, l = CONTENTS_OPEN[name]
    return composite(s - 1, l - 1)


def is_open(name, state):
    return state["stage_value_max"] >= open_value(name)


# ---------- nâng cấp trong lượt ----------
def upgrade_price(kind, lv):
    if lv >= UPGRADE_MAX.get(kind, math.inf):
        return math.inf
    return sig(UPGRADE_BASE[kind] * UPGRADE_GROWTH[kind] ** lv, 3)


def buy_upgrade(state, kind):
    p = upgrade_price(kind, state["upgrades"][kind])
    if state["money"] < p:
        return False
    state["money"] -= p
    state["upgrades"][kind] += 1
    return True


def buy_all_affordable(state):
    """Mua món rẻ nhất cho tới khi hết tiền."""
    while True:
        p, k = min((upgrade_price(k, state["upgrades"][k]), k) for k in UPGRADES)
        if not math.isfinite(p) or not buy_upgrade(state, k):
            return


# ---------- vũ khí ----------
draw_cost = DRAW_COST


def grade_of(gun):
    return gun // VARIANTS_PER_GRADE


def _put(state, gun, slot=None):
    inv = state["inventory"]
    if slot is None:
        if None not in inv:
            return None
        slot = inv.index(None)
    inv[slot] = gun
    state["collected"].add(gun)
    return gun


def draw(state, rng):
    if state["hard"] < DRAW_COST or None not in state["inventory"] or not is_open("Draw", state):
        return None
    state["hard"] -= DRAW_COST
    roll, acc, grade = rng.random() * 100, 0.0, 0
    for g, pct in sorted(DRAW_GRADE_PCT.items()):
        acc += pct
        if roll < acc:
            grade = g
            break
    return _put(state, grade * VARIANTS_PER_GRADE + rng.randrange(VARIANTS_PER_GRADE))


def merge(state, slot1, slot2, rng):
    """Hai vũ khí cùng bậc -> một vũ khí bậc trên (mẫu ngẫu nhiên), đặt vào slot1."""
    inv = state["inventory"]
    a, b = inv[slot1], inv[slot2]
    if a is None or b is None or slot1 == slot2 or grade_of(a) != grade_of(b) or grade_of(a) >= MAX_GRADE:
        return None
    inv[slot2] = None
    return _put(state, (grade_of(a) + 1) * VARIANTS_PER_GRADE + rng.randrange(VARIANTS_PER_GRADE), slot1)


# ---------- Rebirth ----------
def rebirth_gain(reached):
    return math.floor(REBIRTH_GAIN_GROWTH ** ((reached - REBIRTH_GAIN_FROM) / 10))


def rebirth_price(track, lv):
    return sig(REBIRTH_PRICE_BASE[track] * REBIRTH_PRICE_GROWTH[track] ** lv, 3)


def rebirth_value(track, lv):
    """% cộng thêm (Damage, Money: nhân dồn theo cấp); Unit: số đơn vị cộng thêm."""
    if track == "Unit":
        return lv
    return 100.0 * ((1 + REBIRTH_VALUE_PCT[track] / 100) ** lv - 1)


def do_rebirth(state):
    """Giữ vũ khí, tiền cứng, nâng cấp vĩnh viễn; mất vị trí, tiền, nâng cấp trong lượt."""
    state["rebirth_cur"] += rebirth_gain(state["rebirth_stage_value_max"])
    state.update(stage=0, level=0, money=0.0, rebirth_stage_value_max=0,
                 rebirth_count=state["rebirth_count"] + 1, upgrades={k: 0 for k in UPGRADES})


# ---------- offline ----------
def offline_time_per_clear(combat_time, boss_entry_time):
    return combat_time + boss_entry_time + STAGE_CLEAR_DELAY


def offline_run(state, absent_s, time_per_clear, money_per_clear):
    t = min(absent_s, OFFLINE_CAP_S)
    if time_per_clear > 0:
        state["money"] += t / time_per_clear * money_per_clear * OFFLINE_EFFICIENCY


# ---------- state ----------
def new_state():
    return dict(stage=0, level=0, stage_value_max=0, rebirth_stage_value_max=0, rebirth_count=0,
                money=0.0, hard=0.0, rebirth_cur=0.0, inventory=[None] * INVENTORY_SIZE, collected=set(),
                upgrades={k: 0 for k in UPGRADES})


# ---------- kiểm ca ----------
def run_case(case):
    got = globals()[case["fn"]](*case.get("args", []))
    exp, tol = case["expect"], case.get("tol", 1e-9)
    ok = abs(got - exp) <= tol * max(1.0, abs(exp)) if isinstance(exp, (int, float)) else got == exp
    return ok, got


if __name__ == "__main__":
    cases = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "cases.json"), encoding="utf-8"))
    bad = 0
    for c in cases:
        ok, got = run_case(c)
        bad += not ok
        print(("PASS" if ok else "FAIL"), c["name"], "->", got, "" if ok else f"(mong {c['expect']})")
    raise SystemExit(1 if bad else 0)
