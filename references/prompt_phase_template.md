# Khung prompt phase cho harness (skill 17)

Nếu bộ tham chiếu có `prompt_template` (`ref.py get prompt_template`), dùng khung đó thay cho khung này. Prompt viết tiếng Anh (harness đọc code và tài liệu tiếng Anh tốt hơn); tài liệu GDD trong pack có thể tiếng Việt. Thay `<...>`.

```markdown
# <Game> Phase <N>: <tóm tắt phạm vi trong một dòng>

<Một đoạn 2–4 câu: phase này thêm gì cho người chơi và vì sao. Phase sau làm gì, "do not start it".>

## Source of truth
`<pack path>/` holds the design and, if used, the reference pack. Read before you write code:
- `output/gdd/<NN>_<tab>.md`: <what for>. ...
- `data/phase<N>/*.csv`: every number for this phase.
- `reference_model/rules_ref.py` + `cases.json`: executable formulas; parity tests must match.
- Reference source for each mechanic: `<reference file>` §<x> (<function or table>), ...
- Evidence labels: ✅ read in code and cross-checked, ☑️ read once, 🟢 data, 🔵 computed, 🟠 inferred. Implement ✅/☑️/🟢 exactly. For 🟠, implement the stated reading and log it as a D-entry.

Name mapping (`START_HERE.md`): <reference term> = <game term>, ...

## Hard constraints
- Use the formulas and constants as written in the files above. Do not simplify, round, rescale or "improve" them. Each rule in code gets a comment with its source, e.g. `// formulas.md §2 damage chain`.
- Do NOT change any earlier-phase formula or number: <list files>. All existing tests must still pass.
- Copy the tables you use into `data/phase<N>/`, byte for byte. Extend `tools/gen_balance.py` and add parity tests like earlier phases.
- Currencies stay <list>. No new currency.
- Never ship names, display text or asset keys of the reference game. Use the names in `START_HERE.md` and art per `steps/14_art/art_bible.md`.
- Ads and IAP: hooks only unless this phase says otherwise. Every ad or paid path goes through `RewardRouter.Grant(reward)` and is disabled by a config flag.
- A constant the pack does not have: search the reference files listed above first. If not found, make it a named config value, pick a start value, log it as **PROPOSED — needs approval** with where the real value may live, list it at the top of the report.
- If a feature can only be built by changing an earlier number or rule, stop and ask.
- Log every choice in `DECISIONS.md` as the next D-numbers: what, why, source file + section, the one place to revert.

## Prerequisites (check before starting)
- <earlier prompts / stories that must be done>

## Task 1: <feature>
Source: <files + sections>.
- Unlock: <ContentsOpen row, unlock rule>.
- Rules: <bullets, each with its source>.
- UI: <what the player sees>.
- Analytics: <events from steps/13_analytics/events.csv>.
- Tests: <list of concrete cases>.

## Task 2: ...

## Acceptance
- <observable checks a reviewer can run, including parity and simulator if tables changed>

## Report format
1. PROPOSED values (table: name, value, why, where the real value may live).
2. What was built, per task, with file paths.
3. Tests added and their results.
4. D-entries added.
5. Open questions.

## Do not
- <out-of-scope features, later phases, refactors of earlier code>
```
