Tiếng Việt: README.md

# idle-rpg-studio

A Claude Code plugin with 18 skills for designing a complete, original Idle RPG. The skills cover every step: direction interview, story, weapons and gacha, formulas, progression, economy, IAP, balance simulator, player journey, LiveOps, analytics, art brief, a full GDD and a handoff pack for the development team.

Every numeric table is stored as schema-checked CSV, exports to Excel, and each row has a source column that tells where the number came from.

## Installation

Requires Claude Code and Python 3.10+ with `pyyaml`, `openpyxl` (`pip3 install pyyaml openpyxl`; add `matplotlib` for simulator charts).

In Claude Code:

```
/plugin marketplace add vietanha34/idle-rpg-studio
/plugin install idle@idle-rpg-studio
```

Update: `/plugin marketplace update idle-rpg-studio`.

## Usage

Open Claude Code in the repo of a new game (or an empty folder), then:

```
/idle:studio new Cat Pilot         # creates design/cat-pilot/ and starts the interview
/idle:studio                       # runs the next step
/idle:studio status                # shows the 17 steps (17 is optional) and which are stale
/idle:studio rerun arsenal         # re-runs one step
/idle:handoff                      # (optional) exports the handoff pack for dev/harness when needed
/idle:ref ~/packs/my-ref.zip       # checks a reference pack before using it
/idle:diff                         # re-runs the simulator after a change and compares before/after
/idle:playground                   # play page: battle, upgrades, tuning sliders, onboarding script
```

The first time you run `all`, the studio asks for a **run mode** (change it later with `/idle:studio mode`):

| Mode | How it runs | Estimate |
| --- | --- | --- |
| `sequential` | one step at a time | cheapest, slowest |
| `parallel` | steps whose inputs are ready run at the same time as subagents: {03, 05} → 04 → {06, 14} … {12, 13} | ~20–30% faster, ~20–40% more tokens |
| `max` | like `parallel`, plus a review split across 4 agents and one agent per GDD tab | ~30–40% faster, ~50–100% more tokens |

Steps that ask the user questions or have an approval point (01, 02, 06, 10; 17 when run) always run in the main session. The simulator always runs profiles across multiple processes (no token cost). Dependencies between steps live in `references/pipeline.yaml` (`after`).

Each skill can also be called on its own: `/idle:interview`, `/idle:arsenal`, `/idle:simulator`...

The interview follows the language you write in: write in English and it asks in English (`references/interview.en.yaml`).

## Design folder

```
design/<slug>/
  README.md        start here
  output/          final results: gdd/, excel/GameData.xlsx, handoff/
  data/            source of truth: every numeric CSV table
  steps/           per-step drafts, numbered 01–15
  decisions.md     decisions, proposed numbers awaiting approval
  glossary.yaml    name table
  .studio/         internal state (state.json, decision drafts)
```

Folders created with version ≤ 0.5.2 (old layout): run `python3 <plugin>/scripts/studio_state.py migrate` at the game repo root, or `/idle:studio migrate`.

## 18 skills

| # | Skill | Stage | Main output |
| --- | --- | --- | --- |
| 00 | studio | orchestration | `README.md`, `decisions.md`, `.studio/state.json` |
| 01 | interview | A Direction | `steps/01_vision/answers.yaml`, `brief.md` |
| 02 | world-story | A | `steps/02_story/world.md`, `characters.csv`, `chapters.csv`, `dialog.csv`, `glossary.yaml` |
| 03 | core-loop | A | `steps/03_loop/core_loop.md`, `data/ContentsOpen.csv` |
| 04 | hero-system | B Content | `data/HeroAxis.csv`, `output/excel/Heroes.xlsx` |
| 05 | arsenal | B | `data/{Weapon,Grade,Skill,Effect,Gacha}.csv`, `output/excel/Arsenal.xlsx` |
| 06 | formulas | C Numbers | `steps/06_formulas/formulas.md`, `rules_ref.py`, `cases.json`, `data/Define.csv` |
| 07 | progression | C | `data/{WaveInfo,StageInfo,BossInfo,RebirthUpgradeInfo}.csv` |
| 08 | economy | C | `data/{Currency,Sources,Sinks,AdPlacement}.csv` |
| 09 | monetization | C | `data/{IAPPacks,ShopProduct,Pass,VipTiers}.csv` |
| 10 | simulator | D Validation | `steps/10_sim/out/*`, `steps/10_sim/sim_report.md` |
| 11 | player-journey | D | `steps/11_journey/{journey.md,FTUE.csv,UnlockRules.csv,OnboardingFlow.csv,onboarding_check.md,StuckFixes.csv,OfferTriggers.csv}` |
| 12 | liveops | E Operations | `steps/12_liveops/LiveOpsCalendar.csv`, `data/MissionInfo.csv` |
| 13 | analytics | E | `steps/13_analytics/{kpi.md,events.csv,remote_config.csv,ab_tests.md}` |
| 14 | art-audio-brief | E | `steps/14_art/{art_bible.md,AssetList.csv,AudioList.csv,screens.md}` |
| 15 | design-review | F Packaging | `steps/15_review/review.md` |
| 16 | gdd-compile | F | `output/gdd/00–13`, `output/excel/GameData.xlsx` |
| 17 | harness-handoff | F | `output/handoff/{tech_spec.md,START_HERE.md,prompt_phaseN.md,pack/}` |

Approval points (the skill stops and waits for your confirmation): after 01, after 06, after 10. Step 17 (handoff) is optional: once step 16 is done, the studio asks whether to export now; if you choose later, type `/idle:handoff` when you need it.

## Game types

The first interview question picks the game type (`references/genres.yaml`):

| Type | Example | Simulator |
| --- | --- | --- |
| `defense_shooter` (default) | auto turrets, enemies advance in waves, you can lose | `scripts/default_model.py` |
| `resource_depletion` | chop trees, mine; when a zone runs out you move to a new one; no losing, optional processing chain | `scripts/depletion_model.py` |
| `hero_squad` | a team of 5 heroes auto-battles through stages; level up with gold and XP, summon, star up with duplicates, AFK chest; no Rebirth by default | `scripts/squad_model.py` |

Each type has a terminology map (enemy → resource node, weapon → tool...) and per-skill notes (`references/genres/<type>.md`). Adding a type = one entry in `genres.yaml`, one notes file and (if needed) a model; existing types are unchanged.

## Reference pack (optional)

The plugin ships no data from any game. If you have a **reference pack** (formulas, constants, tables and notes from an analyzed sample game), the skills take numbers from it and record the source of every row. Without one, every number is a proposal checked by the simulator.

A reference pack is a folder or zip file with `ref.yaml` at its root:

```yaml
kind: idle_reference_pack
format: 1
name: "Sample game name"
genre: defense_shooter          # the pack's game type: an id or a list of ids from references/genres.yaml
rules: rules.md                 # pack-specific rules: source order, how to cite sources
notes_dir: skill_notes          # skill_notes/<skill>.md: specific guidance for each skill
glossary_seed: glossary.yaml    # original terms that must be renamed
model:
  rules_ref: model/rules_ref.py # runnable formulas (contract in scripts/default_model.py)
  sim_config: sim.yaml          # baseline values for the simulator
tables: {constants: ..., weapon: ..., wave: ...}
columns: {wave: {enemy_count: <column name in the source table>, ...}}
originality: {banned_terms: [...], banned_regex: [...], label_columns: [...]}
```

Point to a pack: answer the first interview question, or `/idle:studio ref <path>`, or the `IDLE_REF` environment variable. Show the current pack: `python3 scripts/ref.py show`.

Check a pack before using it: `/idle:ref <path>` (or `python3 scripts/ref.py check <path> --sim`). The command checks the manifest, every path, the game type, the `rules_ref.py` contract with the simulator (and runs the file's own self-check), table columns, then does a 1-day simulator test run; finally it reports which steps the pack can be used for.

### No reference pack: starter pack

The `defense_shooter` type has a starter pack in `starter/defense_shooter/`: `rules_ref.py`, a weapon table (13 tiers) and a wave table (60 stages) with PROPOSED numbers, not taken from any game, tuned to pass the simulator's default milestone gate. Skill 06 copies it as a starting point; the simulator uses it automatically for the parts of the game not yet designed (it prints a `[sim] ...` line). The `resource_depletion` and `hero_squad` types need no pack of their own because their models have default formulas; the defaults in `templates/sim/sim_config_depletion.yaml` and `sim_config_squad.yaml` are also tuned to pass that file's milestone gate. See `starter/README.md`.

## Interview (skill 01)

- The first question is about the reference pack: use one or not, its path, how closely to follow it (keep numbers / keep the framework / ideas only), and which parts to take.
- Round 0 confirms each studio standard item (engine, platform, orientation, offline, phase 1 monetization, art, team, MVP scope), one question per item.
- Six more rounds: fantasy and feeling, gameplay, progression, monetization, story, market and operations.
- Every question says why it is asked; follow-up questions appear based on earlier answers.
- Engine (Unity, Godot, web Three.js/Phaser/PixiJS, or no engine so Claude can suggest one) and art style (3D, 2D, pixel, with a sub-style; or let Claude suggest) are always asked, even in Quick mode.
- Two modes: Deep (about 80 questions) and Quick (about 45 core questions).
- Edit studio standards in `references/studio_defaults.yaml`, and questions in `references/interview.yaml` (English: `references/interview.en.yaml`; keep both in sync with `python3 scripts/check_i18n.py`).

## Scripts (`scripts/`)

| Script | Job |
| --- | --- |
| `studio_state.py` | init / status / next / ready / mode / done / approve / reset / decisions; hashes inputs to detect stale steps; file locks so several agents can write at once; merges `.studio/decisions/<skill>.md` drafts |
| `validate.py` | checks CSVs against `templates/schemas.yaml`: columns, types, ranges, keys, foreign keys, gacha rates |
| `export_xlsx.py` | CSV → `output/excel/*.xlsx` (unapproved proposed rows highlighted yellow); `--all-in-one` produces `GameData.xlsx` |
| `import_xlsx.py` | edited Excel → CSV, prints the diff before `--write` |
| `originality_scan.py` | scans for names, trademarks and asset keys of the reference game (per `ref.yaml` and the glossary) |
| `ref.py` | points to, shows and reads the reference pack; `ref.py starter` prints the starter pack; `ref.py check` checks a pack (`ref_check.py`) |
| `sim_core.py` + `default_model.py` | 30-day progression simulator, multiple player profiles, milestones, stuck points, ±20% deviation gate; the game's formulas plug in through `rules_ref.py` |
| `onboarding_check.py` | checks step 11's `UnlockRules.csv` and `OnboardingFlow.csv`: static checks of expressions and flow, then replays the sim model per profile through every choice branch; writes `onboarding_check.md` (mermaid diagram) and `.json` |
| `check_i18n.py` | checks that `interview.en.yaml` has the same structure as `interview.yaml` |
| `sim_html.py` | simulator results → one HTML page (works offline, light/dark, readable on a phone) to view or share with the team |
| `playground.py` | single-file HTML play page: battle view with DPS/HP/boss, upgrades, draw/merge, Rebirth, offline, ×1–×1000 speed, charts, tuning sliders with export; runs the onboarding script in the page (`/idle:playground`) |
| `sim_diff.py` | `snapshot` / `compare` / `run`: compares simulator results before/after a change and lists the steps to re-run (`/idle:diff`) |

## Testing

- Scripts: `python3 -m unittest discover tests` (or `pytest tests`). Covers `studio_state` (init, done, approve, staleness, optional steps, draft merging, migrate), `validate`/`export_xlsx`/`import_xlsx`/`originality_scan`, `ref.py check`, the simulator for both game types without a reference pack (passing the default milestone gate), parallel runs giving the same result as sequential ones, and the English interview staying in sync.
- Skill behavior: `claude plugin eval .` runs the cases in `evals/` (design folder structure, optional handoff step, simulator without a reference pack, blocking copies of other games, checking a broken reference pack). The `ref-check` case needs `--scaffold --allow-tools Bash` (and a machine with a shell sandbox, e.g. bubblewrap on Linux). Each run costs API money on your account; use `--case <name> --runs 1` when you only changed one skill.

## Folders

- `skills/<name>/SKILL.md`: the 18 skills.
- `commands/`: the `/idle:handoff`, `/idle:ref`, `/idle:diff` and `/idle:playground` commands.
- `starter/`: starter packs per game type.
- `tests/`, `evals/`: script tests and skill behavior tests.
- `references/`: shared rules, step order (`pipeline.yaml`), interview question banks, studio standards, design principles, GDD outline, handoff prompt template.
- `templates/`: table schemas, design folder skeleton, simulator config, unlock and onboarding script samples (`templates/onboarding/`).

## Known limitations

- The default simulator model has a few approximations, marked `PROPOSED`; skill 10 replaces them with the game's formulas.
- The simulator uses Python floats, which overflow around 1e308. Profiles that overflow are listed in `summary.json` (`overflow_profiles`).

## Changelog

- **0.8.0**:
  - Unlock and onboarding script (step 11): `UnlockRules` (when each feature unlocks, UI before unlock, story reason) and `OnboardingFlow` (state machine: dialog, pointer, block, forced A/B choice, reward, unlock, resume rules), templates in `templates/onboarding/`.
  - `onboarding_check.py`: static checks of expressions and flow, then replays the sim model through every choice branch: features that never unlock, unlocked but unused, used before unlock, stuck steps, long blocks, ContentsOpen mismatch; mermaid diagram for the GDD.
  - `/idle:playground`: single-file play page for every genre (tables precomputed with the real formulas), with tuning sliders and the onboarding script running in the page.
  - No reference pack: the interview offers the starter pack, reverse engineering a similar game with REA (`ref.py rea-status`, `rea-request`), or an existing pack. Pack standard in `references/ref_pack_spec.md`, skeleton in `templates/ref_pack/`.
  - Schemas support `enum` (validated, Excel dropdown).
- **0.7.0**:
  - Starter pack `starter/defense_shooter/` (rules_ref.py, weapon and wave tables, tuned PROPOSED numbers): the simulator runs without a reference pack; the resource-depletion defaults are also tuned to pass the milestone gate.
  - New game type `hero_squad` (hero team, summons, star ups, AFK chest) with its own simulator model.
  - `/idle:ref`: checks a reference pack (manifest, paths, rules_ref contract, table columns, a test sim run).
  - `/idle:diff`: compares the simulator before/after a change; `sim_html.py`: a shareable simulator results page.
  - Excel export has filters, number formats, foreign-key dropdowns, a table of contents, `_Curves` (cell names from Define) and `_Rates` (gacha rate totals as formulas).
  - English interview and README.
  - The `.studio/.lock` file lock has a wait timeout (`IDLE_LOCK_TIMEOUT`, default 120 s) and reports which process holds it.
  - Script tests (`tests/`) and skill behaviour eval cases (`evals/`).
- **0.6.1**: step 17 (handoff pack) is now optional: asked after 16 is done, exported later with `/idle:handoff`; `studio_state.py skip`.
- **0.6.0**: reorganized the design folder: `output/` (GDD, Excel, handoff), `data/`, `steps/01–15`, `.studio/`; a `README.md` in the design folder; `migrate` command for old folders.
- **0.5.2**: engine and art style are always asked, with option lists (Unity, Godot, web, no engine; 3D, 2D, pixel and sub-styles); Claude suggests when the user hasn't decided; Web and PC added as platforms.
- **0.5.1**: `ref.yaml` has `genre` (one type or a list); a pack of a different game type is reference-only; the resource depletion simulator loads `model.rules_ref` from a pack of the same type.
- **0.5.0**: added the `resource_depletion` game type (chop, mine, clear one zone and move to the next) with its own simulator model; a "Game type" interview question and follow-ups; defense shooter stays the default.
- **0.4.0**: parallel runs with subagents (`parallel`, `max` modes, with a cost warning at start); `pipeline.yaml` has `after`; `studio_state.py ready`, `mode`, file locks, per-step decision drafts; the simulator runs profiles in parallel.
- **0.3.0**: separated reference data from the plugin; skills read the reference pack through `ref.yaml` (`scripts/ref.py`); the interview asks about the reference pack first.
- **0.2.0**: deeper interview, round 0 asks about each studio standard item separately, follow-up questions, reasons for asking, Deep / Quick modes.
- **0.1.0**: first release, 18 skills.
