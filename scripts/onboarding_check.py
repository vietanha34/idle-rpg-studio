#!/usr/bin/env python3
"""Kiểm kịch bản mở khoá tính năng và kịch bản tân thủ (bước 11).

  onboarding_check.py [--design D] [--profile f2p_active] [--days 3] [--no-sim] [--idle-gap 10]

Đọc $D/steps/11_journey/UnlockRules.csv, OnboardingFlow.csv và $D/data/ContentsOpen.csv.

Kiểm tĩnh: biểu thức sai cú pháp hoặc dùng biến lạ, id bước không tồn tại (next, branches, skip_to, step.<id>),
bước không tới được từ bước đầu, vòng lặp, lựa chọn thiếu nhánh, sets sai dạng, tính năng của ContentsOpen thiếu luật mở.

Kiểm động: chạy lại model simulator của $D/steps/10_sim (model.py, sim_config.yaml, profiles.yaml; thiếu thì
dùng model và mẫu của kiểu game) theo một hồ sơ, đi hết mọi tổ hợp nhánh choice (tối đa --max-paths), và báo:
tính năng không mở trong số ngày mô phỏng; mở rồi mà quá --idle-gap phút chơi chưa dùng; model cho dùng trước
khi luật mở; bước chờ mãi không bắt đầu hoặc không xong; block quá max_min; luật mở lệch ContentsOpen quá 1 phút.

Ngôn ngữ biểu thức (cột condition, used_when, enter_when, done_when):
  biến      stage, level (đếm từ 1, vị trí cao nhất từng đạt), cur_stage, cur_level (vị trí hiện tại),
            purchases, draws, merges, summons, stars, rebirths, play_min, day, session
  tiền tố   step.<id> (đã xong), choice.<id> (lựa chọn, chuỗi), feature.<tên> (đã mở), flag.<tên>,
            buy.<nâng cấp> (cấp), m.<số đo của model>, ms.<mốc của model>
  hàm       reached(S, L=1): vị trí cao nhất ≥ (stage S, level L)
  toán tử   >= <= > < == != (= cũng hiểu là ==), AND OR NOT, ngoặc, số, 'chuỗi', true, false
Biểu thức rỗng: enter_when = bắt đầu ngay khi tới lượt; done_when = xong ngay (dialog, reward, unlock, choice).

Kết quả: $D/steps/11_journey/onboarding_check.md (kèm sơ đồ mermaid) và onboarding_check.json.
Mã thoát 1 nếu có ERROR.
"""
import argparse
import ast
import csv
import itertools
import json
import os
import re
import sys

import yaml

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)

SCALARS = {"stage", "level", "cur_stage", "cur_level", "purchases", "draws", "merges", "summons", "stars",
           "rebirths", "play_min", "day", "session"}
PREFIXES = {"step", "choice", "feature", "flag", "buy", "m", "ms"}
FUNCS = {"reached"}
TYPES = ("dialog", "point", "block", "choice", "reward", "unlock")
INSTANT = ("dialog", "reward", "unlock", "choice")
USE_DEFAULT = (("draw", "draws > 0"), ("summon", "summons > 0"), ("merge", "merges > 0"),
               ("rebirth", "rebirths > 0"), ("star", "stars > 0"), ("upgrade", "purchases > 0"),
               ("level", "purchases > 0"))


# ---------- biểu thức ----------
class ExprError(ValueError):
    pass


class Expr:
    def __init__(self, src, code, refs):
        self.src, self.code, self.refs = src, code, refs

    def __call__(self, env):
        return bool(eval(self.code, {"__builtins__": {}}, env))  # noqa: S307 (AST đã lọc)


_OPS = (ast.Expression, ast.BoolOp, ast.And, ast.Or, ast.UnaryOp, ast.Not, ast.USub, ast.Compare, ast.Eq,
        ast.NotEq, ast.Lt, ast.LtE, ast.Gt, ast.GtE, ast.Load, ast.BinOp, ast.Add, ast.Sub, ast.Mult, ast.Div)


def compile_expr(src):
    """Biên dịch biểu thức sang code Python an toàn. Trả None nếu rỗng; ExprError nếu sai."""
    s = (src or "").strip()
    if not s:
        return None
    py = re.sub(r"\bAND\b", " and ", s)
    py = re.sub(r"\bOR\b", " or ", py)
    py = re.sub(r"\bNOT\b", " not ", py)
    py = re.sub(r"\btrue\b", "True", py, flags=re.I)
    py = re.sub(r"\bfalse\b", "False", py, flags=re.I)
    py = re.sub(r"(?<![<>=!])=(?!=)", "==", py)
    try:
        tree = ast.parse(py.strip(), mode="eval")
    except SyntaxError as e:
        raise ExprError(f"sai cú pháp: {s}") from e
    refs = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Constant):
            if not isinstance(node.value, (int, float, str, bool)):
                raise ExprError(f"hằng không hỗ trợ trong: {s}")
        elif isinstance(node, ast.Name):
            if node.id not in SCALARS | PREFIXES | FUNCS:
                raise ExprError(f"biến lạ '{node.id}' trong: {s}")
            if node.id in SCALARS:
                refs.add(("var", node.id))
        elif isinstance(node, ast.Attribute):
            if not isinstance(node.value, ast.Name) or node.value.id not in PREFIXES:
                raise ExprError(f"tiền tố lạ trong: {s} (dùng {', '.join(sorted(PREFIXES))})")
            refs.add((node.value.id, node.attr))
        elif isinstance(node, ast.Call):
            if not isinstance(node.func, ast.Name) or node.func.id not in FUNCS or node.keywords \
                    or not 1 <= len(node.args) <= 2:
                raise ExprError(f"hàm không hỗ trợ trong: {s} (chỉ reached(S, L))")
            refs.add(("var", "stage"))
        elif not isinstance(node, _OPS):
            raise ExprError(f"cú pháp không hỗ trợ ({type(node).__name__}) trong: {s}")
    for node in ast.walk(tree):
        if isinstance(node, ast.Name) and node.id in PREFIXES and not any(
                isinstance(p, ast.Attribute) and p.value is node for p in ast.walk(tree)):
            raise ExprError(f"'{node.id}' cần tên phía sau (vd. {node.id}.x) trong: {s}")
    return Expr(s, compile(tree, "<expr>", "eval"), refs)


class NS:
    """Không gian tên cho tiền tố (step., feature. ...): thiếu tên thì trả giá trị mặc định."""

    def __init__(self, data, default):
        self._d, self._default = data, default

    def __getattr__(self, k):
        if k.startswith("_"):
            raise AttributeError(k)
        return self._d.get(k, self._default)


def _num(v):
    if isinstance(v, bool):
        return int(v)
    if isinstance(v, (int, float)):
        return v
    try:
        return float(v)
    except (TypeError, ValueError):
        return v


# ---------- đọc bảng ----------
def read_csv(p):
    if not os.path.isfile(p):
        return None
    with open(p, encoding="utf-8-sig", newline="") as f:
        return [{k: (v or "").strip() for k, v in r.items() if k} for r in csv.DictReader(f)]


def parse_pairs(s, sep):
    """'A=x;B=y' -> [('A','x'), ('B','y')]."""
    out = []
    for part in (s or "").split(";"):
        part = part.strip()
        if not part:
            continue
        if sep not in part:
            raise ValueError(part)
        k, v = part.split(sep, 1)
        out.append((k.strip(), v.strip()))
    return out


_SET = re.compile(r"^(state|flag)\.([A-Za-z_]\w*)\s*(\+=|-=|=)\s*(.+)$")


def parse_sets(s):
    out = []
    for part in (s or "").split(";"):
        part = part.strip()
        if not part:
            continue
        m = _SET.match(part)
        if not m:
            raise ValueError(part)
        kind, key, op, val = m.groups()
        v = yaml.safe_load(val)
        if op != "=" and not isinstance(v, (int, float)):
            raise ValueError(part)
        out.append((kind, key, op, v))
    return out


class Issues(list):
    def add(self, level, where, msg, path=None):
        key = (level, where, msg)
        for i in self:
            if (i["level"], i["where"], i["msg"]) == key:
                if path and path not in i["paths"]:
                    i["paths"].append(path)
                return
        self.append({"level": level, "where": where, "msg": msg, "paths": [path] if path else []})


# ---------- kiểm tĩnh ----------
def load_spec(d, issues):
    j = os.path.join(d, "steps", "11_journey")
    rules = read_csv(os.path.join(j, "UnlockRules.csv"))
    flow = read_csv(os.path.join(j, "OnboardingFlow.csv"))
    co = read_csv(os.path.join(d, "data", "ContentsOpen.csv")) or []
    if rules is None:
        issues.add("ERROR", "UnlockRules", "thiếu steps/11_journey/UnlockRules.csv")
        rules = []
    if flow is None:
        issues.add("ERROR", "OnboardingFlow", "thiếu steps/11_journey/OnboardingFlow.csv")
        flow = []
    spec = {"rules": [], "steps": {}, "order": [], "co": co}

    def expr(src, where):
        try:
            return compile_expr(src)
        except ExprError as e:
            issues.add("ERROR", where, str(e))
            return None

    for i, r in enumerate(rules, start=2):
        f = r.get("feature", "")
        where = f"UnlockRules:{i} {f}"
        if not f:
            issues.add("ERROR", where, "feature rỗng")
            continue
        cond = expr(r.get("condition"), where)
        if cond is None and not r.get("condition"):
            issues.add("ERROR", where, "condition rỗng")
        used_src = r.get("used_when") or next((u for k, u in USE_DEFAULT if k in f.lower()), "")
        spec["rules"].append({"feature": f, "cond": cond, "used": expr(used_src, where) if used_src else None,
                              "used_src": used_src, "ui_before": r.get("ui_before", ""), "row": i})
        if r.get("ui_before") and r["ui_before"] not in ("hidden", "locked_hint", "teaser"):
            issues.add("ERROR", where, f"ui_before='{r['ui_before']}' không thuộc hidden|locked_hint|teaser")
        if r.get("ui_before") in ("locked_hint", "teaser") and not r.get("hint_text_key"):
            issues.add("WARN", where, "UI trước khi mở là locked_hint/teaser nhưng chưa có hint_text_key")
    features = {r["feature"] for r in spec["rules"]}

    for i, r in enumerate(flow, start=2):
        sid, typ = r.get("id", ""), r.get("type", "")
        where = f"OnboardingFlow:{i} {sid}"
        if not re.fullmatch(r"[A-Za-z_]\w*", sid or ""):
            issues.add("ERROR", where, "id phải là chữ, số, gạch dưới và không bắt đầu bằng số")
            continue
        if sid in spec["steps"]:
            issues.add("ERROR", where, "id trùng")
            continue
        if typ not in TYPES:
            issues.add("ERROR", where, f"type='{typ}' không thuộc {'|'.join(TYPES)}")
        st = {"id": sid, "type": typ, "row": i, "enter": expr(r.get("enter_when"), where),
              "done": expr(r.get("done_when"), where), "next": r.get("next", ""), "target": r.get("target", ""),
              "options": [], "branches": {}, "sets": [], "resume": r.get("resume", "") or "continue",
              "max_min": _num(r.get("max_min")) if r.get("max_min") else None, "raw": r}
        try:
            st["options"] = parse_pairs(r.get("choice_options"), "=")
        except ValueError as e:
            issues.add("ERROR", where, f"choice_options sai dạng '{e}' (đúng: A=Nhãn;B=Nhãn)")
        try:
            st["branches"] = dict(parse_pairs(r.get("branches"), ">"))
        except ValueError as e:
            issues.add("ERROR", where, f"branches sai dạng '{e}' (đúng: A>id;B>id)")
        try:
            st["sets"] = parse_sets(r.get("sets"))
        except ValueError as e:
            issues.add("ERROR", where, f"sets sai dạng '{e}' (đúng: state.hard+=200;flag.x=1)")
        if typ in ("point", "block") and not r.get("done_when"):
            issues.add("ERROR", where, f"bước {typ} cần done_when")
        if typ in ("point", "block") and not st["target"]:
            issues.add("WARN", where, f"bước {typ} chưa có target (phần tử UI tay chỉ vào)")
        if typ == "block" and st["max_min"] is None:
            issues.add("WARN", where, "bước block nên có max_min (phút tối đa bị khoá)")
        if typ == "choice":
            if len(st["options"]) < 2:
                issues.add("ERROR", where, "bước choice cần ít nhất 2 lựa chọn trong choice_options")
            keys = {k for k, _ in st["options"]}
            for k in st["branches"]:
                if k not in keys:
                    issues.add("ERROR", where, f"nhánh '{k}' không có trong choice_options")
            for k in keys - set(st["branches"]):
                if not st["next"]:
                    issues.add("ERROR", where, f"lựa chọn '{k}' không có nhánh và bước không có next")
        elif st["options"] or st["branches"]:
            issues.add("WARN", where, "choice_options/branches chỉ dùng cho bước choice")
        if typ == "unlock" and st["target"] and st["target"] not in features:
            issues.add("WARN", where, f"mở tính năng '{st['target']}' chưa có dòng trong UnlockRules")
        if typ == "unlock" and not st["target"]:
            issues.add("ERROR", where, "bước unlock cần target = tên tính năng")
        if st["resume"] not in ("continue", "restart_step") and not st["resume"].startswith("skip_to:"):
            issues.add("ERROR", where, f"resume='{st['resume']}' không thuộc continue|restart_step|skip_to:<id>")
        spec["steps"][sid] = st
        spec["order"].append(sid)

    steps = spec["steps"]
    unlock_targets = {s["target"] for s in steps.values() if s["type"] == "unlock"}
    for s in steps.values():
        where = f"OnboardingFlow:{s['row']} {s['id']}"
        for nxt in [s["next"]] + list(s["branches"].values()) + \
                ([s["resume"][8:]] if s["resume"].startswith("skip_to:") else []):
            if nxt and nxt not in steps:
                issues.add("ERROR", where, f"trỏ tới bước '{nxt}' không tồn tại")
    for r in spec["rules"]:
        _check_refs(r["cond"], f"UnlockRules:{r['row']} {r['feature']}", steps, features | unlock_targets, issues)
        _check_refs(r["used"], f"UnlockRules:{r['row']} {r['feature']}", steps, features | unlock_targets, issues)
    for s in steps.values():
        for e in (s["enter"], s["done"]):
            _check_refs(e, f"OnboardingFlow:{s['row']} {s['id']}", steps, features | unlock_targets, issues)
    for c in co:
        if c.get("feature") and c["feature"] not in features:
            issues.add("ERROR", f"ContentsOpen {c['feature']}", "tính năng có trong ContentsOpen nhưng thiếu luật trong UnlockRules")

    if spec["order"]:
        seen, todo = set(), [spec["order"][0]]
        while todo:
            x = todo.pop()
            if x in seen or x not in steps:
                continue
            seen.add(x)
            todo += _succ(steps[x])
        for sid in spec["order"]:
            if sid not in seen:
                issues.add("ERROR", f"OnboardingFlow:{steps[sid]['row']} {sid}", "không tới được từ bước đầu")
        cyc = _find_cycle(steps, spec["order"][0])
        if cyc:
            issues.add("WARN", "OnboardingFlow", "có vòng lặp: " + " → ".join(cyc))
    return spec


def _succ(s):
    out = [s["next"]] if s["next"] else []
    out += [v for v in s["branches"].values() if v]
    if s["resume"].startswith("skip_to:"):
        out.append(s["resume"][8:])
    return out


def _find_cycle(steps, start):
    color, stack = {}, []

    def dfs(u):
        color[u] = 1
        stack.append(u)
        for v in _succ(steps[u]):
            if v not in steps:
                continue
            if color.get(v) == 1:
                return stack[stack.index(v):] + [v]
            if not color.get(v):
                r = dfs(v)
                if r:
                    return r
        stack.pop()
        color[u] = 2
        return None

    return dfs(start)


def _check_refs(e, where, steps, features, issues):
    if not e:
        return
    for kind, name in e.refs:
        if kind == "step" and name not in steps:
            issues.add("ERROR", where, f"step.{name}: không có bước này")
        elif kind == "choice" and (name not in steps or steps[name]["type"] != "choice"):
            issues.add("ERROR", where, f"choice.{name}: không có bước choice này")
        elif kind == "feature" and name not in features:
            issues.add("ERROR", where, f"feature.{name}: không có trong UnlockRules")


# ---------- chạy lại sim ----------
def _sim_files(d):
    s = os.path.join(d, "steps", "10_sim")
    model, config, profiles = (os.path.join(s, n) for n in ("model.py", "sim_config.yaml", "profiles.yaml"))
    note = None
    if not os.path.isfile(model):
        g = yaml.safe_load(open(os.path.join(ROOT, "references", "genres.yaml"), encoding="utf-8"))
        ans = os.path.join(d, "steps", "01_vision", "answers.yaml")
        genre = ((yaml.safe_load(open(ans, encoding="utf-8")) or {}).get("gameplay") or {}).get("genre") \
            if os.path.isfile(ans) else None
        genre = genre if genre in g["genres"] else g["default"]
        model = os.path.join(ROOT, g["genres"][genre]["sim_model"])
        config = config if os.path.isfile(config) else os.path.join(ROOT, g["genres"][genre]["sim_config"])
        note = f"chưa có steps/10_sim/model.py: dùng model mặc định của kiểu {genre} (số PROPOSED)"
    if not os.path.isfile(profiles):
        profiles = os.path.join(ROOT, "templates", "sim", "profiles.yaml")
    return model, (config if os.path.isfile(config) else None), profiles, note


def classify(item, cnt):
    """Đổi tên sự kiện của model (log_*.csv) thành bộ đếm."""
    if item.startswith("draw"):
        cnt["draws"] += 1
    elif item.startswith("merge"):
        cnt["merges"] += 1
    elif item.startswith("summon"):
        cnt["summons"] += 1
    elif item.startswith("star"):
        cnt["stars"] += 1
    elif item.startswith("rebirth"):
        cnt["meta"] += 1
    else:
        m = re.match(r"^(\w+?)(?:->(\d+)|\+(\d+))$", item)
        if m:
            name, to, inc = m.groups()
            prev = cnt["buy"].get(name, 0)
            new = int(to) if to else prev + int(inc)
            cnt["buy"][name] = new
            cnt["purchases"] += max(1, new - prev)
        else:
            cnt["purchases"] += 1


def position(st):
    if "zone" in st:
        return st["zone"] + 1, st.get("node", 0) + 1
    return st.get("stage", 0) + 1, st.get("level", 0) + 1


class Run:
    """Một lượt chạy lại sim theo một tổ hợp lựa chọn."""

    def __init__(self, spec, picks, idle_gap):
        self.spec, self.picks, self.idle_gap = spec, picks, idle_gap
        self.cnt = {"draws": 0, "merges": 0, "summons": 0, "stars": 0, "meta": 0, "purchases": 0, "buy": {}}
        self.best = (0, 0)
        self.cur = spec["order"][0] if spec["order"] else None
        self.phase = "wait"            # wait | active | end
        self.t_start = None
        self.done, self.choice, self.flags, self.unlocked, self.first_use = {}, {}, {}, {}, {}
        self.steps_log, self.events = [], []
        self.block_warned, self.restarts = set(), {}
        self.co_want, self.co_at = {}, {}
        for c in spec["co"]:
            try:
                self.co_want[c["feature"]] = (int(float(c["stage"])), int(float(c["level"])))
            except (KeyError, ValueError):
                pass
        self.label = ",".join(f"{k}={v}" for k, v in picks.items()) or "-"

    def env(self, st, model, cfg, t_min, day, sess):
        mt = {k: _num(v) for k, v in (model.metrics(st, cfg) or {}).items()}
        ms = model.milestones(st, cfg) or {}
        cs, cl = position(st)
        best = self.best

        def reached(s, l=1):
            return best >= (s, l)

        return {"stage": best[0], "level": best[1], "cur_stage": cs, "cur_level": cl,
                "purchases": self.cnt["purchases"], "draws": self.cnt["draws"], "merges": self.cnt["merges"],
                "summons": self.cnt["summons"], "stars": self.cnt["stars"], "rebirths": st.get("rebirth_count", 0),
                "play_min": t_min, "day": day, "session": sess, "reached": reached,
                "step": NS(self.done, False), "choice": NS(self.choice, ""), "feature": NS(self.unlocked, False),
                "flag": NS(self.flags, 0), "buy": NS(self.cnt["buy"], 0), "m": NS(mt, 0), "ms": NS(ms, False)}

    def tick(self, st, model, cfg, t_min, day, sess, issues):
        env = self.env(st, model, cfg, t_min, day, sess)
        stamp = {"min": round(t_min, 2), "day": day, "session": sess}
        for f, pos in self.co_want.items():
            if f not in self.co_at and self.best >= pos:
                self.co_at[f] = stamp["min"]
        for r in self.spec["rules"]:
            f = r["feature"]
            if f not in self.unlocked and r["cond"] and r["cond"](env):
                self.unlocked[f] = stamp
                env["feature"] = NS(self.unlocked, False)
            if f not in self.first_use and r["used"] and r["used"](env):
                self.first_use[f] = stamp
                if f not in self.unlocked:
                    issues.add("ERROR", f"UnlockRules {f}", f"model đã cho dùng ({r['used_src']}) ở phút {t_min:.1f} "
                               "trước khi luật mở: model/ContentsOpen và luật lệch nhau", self.label)
        for _ in range(100):
            if self.phase == "end" or not self.cur:
                return
            s = self.spec["steps"][self.cur]
            if self.phase == "wait":
                if s["enter"] and not s["enter"](env):
                    return
                self.phase, self.t_start = "active", t_min
                self.steps_log.append({"id": s["id"], "type": s["type"], "start": stamp, "done": None})
            if s["type"] == "block" and s["max_min"] is not None and t_min - self.t_start > s["max_min"] \
                    and s["id"] not in self.block_warned:
                self.block_warned.add(s["id"])
                issues.add("WARN", f"OnboardingFlow {s['id']}", f"block giữ người chơi quá {s['max_min']:g} phút", self.label)
            if s["done"] is not None:
                if not s["done"](env):
                    return
            elif s["type"] not in INSTANT:
                return
            nxt = s["next"]
            if s["type"] == "choice":
                opt = self.picks.get(s["id"]) or (s["options"][0][0] if s["options"] else "")
                self.choice[s["id"]] = opt
                nxt = s["branches"].get(opt) or s["next"]
            if s["type"] == "unlock" and s["target"]:
                self.unlocked.setdefault(s["target"], stamp)
            for kind, key, op, v in s["sets"]:
                box = self.flags if kind == "flag" else st
                if kind == "state" and key not in st:
                    issues.add("WARN", f"OnboardingFlow {s['id']}", f"sets state.{key}: state của model không có khoá này")
                base = box.get(key, 0)
                box[key] = v if op == "=" else (base + v if op == "+=" else base - v)
            self.done[s["id"]] = True
            self.steps_log[-1]["done"] = stamp
            self.cur, self.phase = nxt, ("wait" if nxt else "end")
            env = self.env(st, model, cfg, t_min, day, sess)

    def session_end(self, t_min):
        if self.phase != "active" or not self.cur:
            return
        s = self.spec["steps"][self.cur]
        self.events.append({"min": round(t_min, 2), "step": s["id"], "resume": s["resume"]})
        if s["resume"].startswith("skip_to:"):
            self.steps_log[-1]["done"] = "bỏ (skip_to)"
            self.cur, self.phase = s["resume"][8:], "wait"
        elif s["resume"] == "restart_step":
            self.restarts[s["id"]] = self.restarts.get(s["id"], 0) + 1
            self.phase = "wait"


def replay(spec, model_path, config, prof, days, picks, idle_gap, issues):
    from sim_core import build_cfg, load_model
    model = load_model(model_path)
    cfg = build_cfg(config, model_path, quiet=True)
    st = model.new_state(cfg)
    st["profile"] = prof
    run = Run(spec, picks, idle_gap)
    t_play = 0.0
    sess_n, sess_min = prof["sessions_per_day"], prof["session_minutes"]
    gap = 86400 / sess_n
    for day in range(days):
        model.daily(st, cfg, day)
        for s in range(sess_n):
            if day or s:
                model.offline(st, cfg, gap - sess_min * 60)
            end = t_play + sess_min * 60
            run.tick(st, model, cfg, t_play / 60, day + 1, s + 1, issues)
            while t_play < end:
                for item in model.buy(st, cfg) + model.spend_meta(st, cfg):
                    classify(item, run.cnt)
                won, sec = model.attempt_level(st, cfg)
                t_play += sec
                model.maybe_rebirth(st, cfg)
                run.best = max(run.best, position(st))
                run.tick(st, model, cfg, t_play / 60, day + 1, s + 1, issues)
            run.session_end(t_play / 60)
    run.total_min = t_play / 60
    return run


def judge(spec, runs, days, idle_gap, issues):
    co_at = {}
    for run in runs:
        steps = spec["steps"]
        if run.phase != "end" and run.cur:
            s = steps[run.cur]
            what = "không bắt đầu (enter_when chưa bao giờ đúng)" if run.phase == "wait" else \
                "bắt đầu nhưng không xong (done_when chưa bao giờ đúng)"
            issues.add("ERROR", f"OnboardingFlow {s['id']}", f"kẹt sau {days} ngày: bước {what}", run.label)
        for r in spec["rules"]:
            f = r["feature"]
            u, fu = run.unlocked.get(f), run.first_use.get(f)
            if not u:
                issues.add("WARN", f"UnlockRules {f}", f"không mở trong {days} ngày mô phỏng", run.label)
            elif r["used"] and not fu:
                issues.add("WARN", f"UnlockRules {f}", f"mở ở phút {u['min']} nhưng tới hết {days} ngày chưa dùng", run.label)
            elif fu and fu["min"] - u["min"] > idle_gap:
                issues.add("WARN", f"UnlockRules {f}", f"mở ở phút {u['min']}, dùng lần đầu ở phút {fu['min']} "
                           f"(> {idle_gap:g} phút): thiếu bước hướng dẫn/nhắc, hoặc nên mở muộn hơn?", run.label)
    return co_at


def co_consistency(spec, runs, issues):
    """So thời điểm luật mở với thời điểm đạt vị trí của ContentsOpen, trong cùng lượt chạy."""
    for run in runs:
        for f, m in run.co_at.items():
            u = run.unlocked.get(f)
            if u and abs(u["min"] - m) > 1.0:
                st, lv = run.co_want[f]
                issues.add("WARN", f"UnlockRules {f}", f"luật mở ở phút {u['min']}, vị trí ContentsOpen (stage {st} "
                           f"level {lv}) đạt ở phút {m}: hai nơi lệch nhau", run.label)
    return runs[0].co_at if runs else {}


# ---------- báo cáo ----------
def mermaid(spec):
    lines = ["flowchart TD"]
    shape = {"choice": ('{"', '"}'), "block": ('[["', '"]]'), "unlock": ('(["', '"])'), "reward": ('(["', '"])')}
    for sid in spec["order"]:
        s = spec["steps"][sid]
        a, b = shape.get(s["type"], ('["', '"]'))
        lines.append(f"  {sid}{a}{sid} · {s['type']}{b}")
    for sid in spec["order"]:
        s = spec["steps"][sid]
        labels = dict(s["options"])
        for k, v in s["branches"].items():
            if v in spec["steps"]:
                lines.append(f"  {sid} -->|{k}: {labels.get(k, '')}| {v}".replace('"', "'"))
        if s["next"] in spec["steps"] and (s["type"] != "choice" or
                                           any(k not in s["branches"] for k, _ in s["options"])):
            lines.append(f"  {sid} --> {s['next']}")
        if s["resume"].startswith("skip_to:") and s["resume"][8:] in spec["steps"]:
            lines.append(f"  {sid} -.->|thoát giữa chừng| {s['resume'][8:]}")
    return "\n".join(lines)


def _fmt(x):
    return "-" if x is None else (x if isinstance(x, str) else f"{x['min']} (n{x['day']}·p{x['session']})")


def write_report(d, spec, issues, runs, co_at, meta):
    out = os.path.join(d, "steps", "11_journey")
    os.makedirs(out, exist_ok=True)
    n_err = sum(i["level"] == "ERROR" for i in issues)
    n_warn = sum(i["level"] == "WARN" for i in issues)
    md = [f"# Kiểm kịch bản tân thủ\n", f"Kết quả: **{'FAIL' if n_err else 'PASS'}** · {n_err} ERROR · {n_warn} WARN · "
          f"{len(runs)} tổ hợp lựa chọn · {meta}\n"]
    if issues:
        md += ["## Vấn đề\n", "| Mức | Ở đâu | Vấn đề | Nhánh |", "| --- | --- | --- | --- |"]
        for i in sorted(issues, key=lambda i: ("ERROR", "WARN", "INFO").index(i["level"])):
            md.append(f"| {i['level']} | {i['where']} | {i['msg']} | {', '.join(i['paths']) or '-'} |")
        md.append("")
    md += ["## Sơ đồ luồng\n", "```mermaid", mermaid(spec), "```\n"]
    if runs:
        md += ["## Tính năng (phút chơi tích cực, ngày·phiên)\n",
               "| Tính năng | UI trước khi mở | Mở | Dùng lần đầu | Theo ContentsOpen |", "| --- | --- | --- | --- | --- |"]
        r0 = runs[0]
        for r in spec["rules"]:
            f = r["feature"]
            md.append(f"| {f} | {r['ui_before']} | {_fmt(r0.unlocked.get(f))} | {_fmt(r0.first_use.get(f))} | "
                      f"{co_at.get(f, '-')} |")
        md.append("")
        for run in runs:
            md += [f"## Dòng thời gian, lựa chọn {run.label}\n", "| Bước | Loại | Bắt đầu | Xong |", "| --- | --- | --- | --- |"]
            for s in run.steps_log:
                md.append(f"| {s['id']} | {s['type']} | {_fmt(s['start'])} | {_fmt(s['done'])} |")
            for e in run.events:
                md.append(f"\nThoát giữa bước `{e['step']}` ở phút {e['min']}: resume = {e['resume']}.")
            md.append("")
    with open(os.path.join(out, "onboarding_check.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(md))
    data = {"pass": not n_err, "errors": n_err, "warnings": n_warn, "issues": issues, "meta": meta,
            "contents_open_min": co_at,
            "runs": [{"choices": run.picks, "steps": run.steps_log, "unlocked": run.unlocked,
                      "first_use": run.first_use, "resumes": run.events, "finished": run.phase == "end"}
                     for run in runs]}
    with open(os.path.join(out, "onboarding_check.json"), "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    return data


def main():
    from studio_state import resolve_design
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--design")
    ap.add_argument("--profile", default="f2p_active")
    ap.add_argument("--days", type=int, default=3)
    ap.add_argument("--idle-gap", type=float, default=10.0, help="phút chơi tối đa từ lúc mở tới lúc dùng lần đầu")
    ap.add_argument("--max-paths", type=int, default=32)
    ap.add_argument("--no-sim", action="store_true", help="chỉ kiểm tĩnh")
    a = ap.parse_args()
    d = resolve_design(a.design)
    issues = Issues()
    spec = load_spec(d, issues)
    runs, co_at, meta = [], {}, "chỉ kiểm tĩnh"
    static_err = any(i["level"] == "ERROR" and i["where"].startswith("OnboardingFlow:") for i in issues)
    if not a.no_sim and spec["order"] and not static_err:
        model_path, config, profiles, note = _sim_files(d)
        if note:
            issues.add("INFO", "sim", note)
        profs = yaml.safe_load(open(profiles, encoding="utf-8"))["profiles"]
        if a.profile not in profs:
            sys.exit(f"không có hồ sơ {a.profile} trong {profiles}")
        prof = profs[a.profile]
        choices = [s for s in spec["order"] if spec["steps"][s]["type"] == "choice" and spec["steps"][s]["options"]]
        combos = list(itertools.islice(itertools.product(*[[k for k, _ in spec["steps"][c]["options"]] for c in choices]),
                                       a.max_paths))
        if choices and len(combos) == a.max_paths:
            issues.add("INFO", "sim", f"chỉ chạy {a.max_paths} tổ hợp lựa chọn đầu (--max-paths)")
        for combo in combos:
            runs.append(replay(spec, model_path, config, prof, a.days, dict(zip(choices, combo)), a.idle_gap, issues))
        judge(spec, runs, a.days, a.idle_gap, issues)
        co_at = co_consistency(spec, runs, issues)
        meta = f"hồ sơ {a.profile}, {a.days} ngày, model {os.path.relpath(model_path, d) if model_path.startswith(d) else os.path.relpath(model_path, ROOT)}"
    elif static_err and not a.no_sim:
        meta = "bỏ qua kiểm động vì luồng có ERROR tĩnh"
    data = write_report(d, spec, issues, runs, co_at, meta)
    for i in issues:
        print(f"{i['level']:5} {i['where']}: {i['msg']}" + (f"  [{', '.join(i['paths'])}]" if i["paths"] else ""))
    print(f"{'PASS' if data['pass'] else 'FAIL'}: {data['errors']} ERROR, {data['warnings']} WARN -> "
          f"{os.path.join(d, 'steps', '11_journey', 'onboarding_check.md')}")
    raise SystemExit(0 if data["pass"] else 1)


if __name__ == "__main__":
    main()
