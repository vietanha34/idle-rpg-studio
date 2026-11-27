"""rules_ref.py của bộ tham chiếu, kiểu defense_shooter (khung trống).

Chuẩn: references/ref_pack_spec.md §4 của plugin `idle`. Giao kèo đầy đủ: docstring scripts/default_model.py.
Mẫu đã điền (số PROPOSED, không lấy từ game nào): starter/defense_shooter/rules_ref.py.

Điền mỗi hằng, mỗi hàm bằng công thức của game gốc. Mỗi chỗ có comment nguồn và nhãn tin cậy:
    HP_GROWTH = 3.09   # [V] RE: <file>:<hàm>
[V] đã kiểm trong code gốc và có ca trong cases.json, [S] đọc từ code, [D] từ bảng config, [I] suy ra.

Chạy file này để kiểm cases.json:
    python3 rules_ref.py      -> in PASS/FAIL từng ca, thoát 1 nếu có ca FAIL
"""
import json
import os


def _todo(name):
    raise NotImplementedError(f"rules_ref.{name}: chưa điền (ref_pack_spec.md §4)")


# ---------- hằng bắt buộc ----------
STAGE_CLEAR_DELAY = None        # TODO: giây chuyển level            # [?] RE: <file>:<hàm>
CONTENTS_OPEN = {}              # TODO: {"Rebirth": (stage, level), "Draw": (stage, level)}, đếm từ 1
draw_cost = None                # TODO: tiền cứng mỗi lượt rút
# FAIL_MONEY_SHARE = 0.0        # tuỳ chọn: phần tiền nhận theo HP đã hạ khi thua (0..1)


# ---------- số học ----------
def sig(x, digits):
    """Làm tròn tới `digits` chữ số có nghĩa, đúng cách game gốc làm tròn."""
    _todo("sig")


# ---------- stage ----------
def levels_of(stage):
    """Số level trong stage (stage đếm từ 0)."""
    _todo("levels_of")


def stage_health(stage):
    """HP một địch thường của stage."""
    _todo("stage_health")


def boss_health(stage):
    _todo("boss_health")


def stage_money(stage):
    """Tiền một địch thường của stage."""
    _todo("stage_money")


def on_win(state):
    """Thắng level: tăng vị trí, cập nhật stage_value_max và rebirth_stage_value_max."""
    _todo("on_win")


def on_fail(state):
    """Thua level: lùi theo luật của game gốc."""
    _todo("on_fail")


# ---------- mở tính năng ----------
def open_value(name):
    """Vị trí (cùng thang với stage_value_max) mở tính năng `name` trong CONTENTS_OPEN."""
    _todo("open_value")


def is_open(name, state):
    _todo("is_open")


# ---------- nâng cấp trong lượt (Power, AtkSpeed, Money) ----------
def buy_all_affordable(state):
    """Mua nâng cấp cho tới khi hết tiền, theo cách người chơi thường mua."""
    _todo("buy_all_affordable")


# ---------- vũ khí ----------
def grade_of(gun):
    """Bậc của vũ khí theo id (khớp cột id của tables/weapon.csv)."""
    _todo("grade_of")


def draw(state, rng):
    """Rút một vũ khí: trừ tiền cứng, đặt vào ô trống; trả id hoặc None."""
    _todo("draw")


def merge(state, slot1, slot2, rng):
    """Gộp hai vũ khí; trả id mới hoặc None nếu không gộp được."""
    _todo("merge")


# ---------- Rebirth ----------
def rebirth_gain(reached):
    """Tiền Rebirth nhận được khi đã tới vị trí `reached`."""
    _todo("rebirth_gain")


def rebirth_price(track, lv):
    _todo("rebirth_price")


def rebirth_value(track, lv):
    """% cộng thêm (Damage, Money) hoặc số đơn vị (Unit) ở cấp `lv`."""
    _todo("rebirth_value")


def do_rebirth(state):
    _todo("do_rebirth")


# ---------- offline ----------
def offline_time_per_clear(combat_time, boss_entry_time):
    _todo("offline_time_per_clear")


def offline_run(state, absent_s, time_per_clear, money_per_clear):
    """Cộng phần thưởng offline vào state (trần thời gian, hiệu suất của game gốc)."""
    _todo("offline_run")


# ---------- state ----------
def new_state():
    """dict có stage, level, stage_value_max, rebirth_stage_value_max, rebirth_count, money, hard,
    rebirth_cur, inventory (list, None = ô trống), collected (set), upgrades {Power, AtkSpeed, Money}."""
    _todo("new_state")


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
    print(f"{len(cases) - bad}/{len(cases)} ca đạt")
    raise SystemExit(1 if bad else 0)
