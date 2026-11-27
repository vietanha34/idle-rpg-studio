# idle-rpg-studio

English: README.en.md

Plugin Claude Code gồm 18 skill để thiết kế trọn một game Idle RPG nguyên bản. Bộ skill đi qua mọi bước: phỏng vấn định hướng, cốt truyện, vũ khí và gacha, công thức, tiến trình, kinh tế, IAP, simulator cân bằng, hành trình người chơi, LiveOps, analytics, art brief, GDD hoàn chỉnh và gói bàn giao cho đội phát triển.

Mọi bảng số lưu dạng CSV có kiểm schema, xuất ra Excel được, và mỗi dòng có cột nguồn để biết số đó từ đâu ra.

## Cài đặt

Cần Claude Code và Python 3.10+ với `pyyaml`, `openpyxl` (`pip3 install pyyaml openpyxl`; thêm `matplotlib` nếu muốn biểu đồ simulator).

Trong Claude Code:

```
/plugin marketplace add vietanha34/idle-rpg-studio
/plugin install idle@idle-rpg-studio
```

Lấy bản mới: `/plugin marketplace update idle-rpg-studio`.

## Dùng

Mở Claude Code ở repo của game mới (hoặc một thư mục trống), rồi:

```
/idle:studio new Mèo phi công      # tạo design/meo-phi-cong/ và bắt đầu phỏng vấn
/idle:studio                       # chạy bước kế tiếp
/idle:studio status                # xem 17 bước (17 tuỳ chọn), bước nào lỗi thời
/idle:studio rerun arsenal         # chạy lại một bước
/idle:handoff                      # (tuỳ chọn) xuất gói bàn giao cho dev/harness khi cần
/idle:ref ~/packs/my-ref.zip       # kiểm tra một bộ tham chiếu trước khi dùng
/idle:diff                         # chạy lại simulator sau khi đổi số, so trước/sau
/idle:playground                   # trang chơi thử: màn đánh, nâng cấp, thanh trượt chỉnh số, kịch bản tân thủ
```

Lần đầu chạy `all`, studio hỏi **chế độ chạy** (đổi lại bằng `/idle:studio mode`):

| Chế độ | Cách chạy | Ước lượng |
| --- | --- | --- |
| `sequential` | một bước một lúc | rẻ nhất, chậm nhất |
| `parallel` | bước nào đủ đầu vào thì chạy cùng lúc bằng subagent: {03, 05} → 04 → {06, 14} … {12, 13} | nhanh hơn ~20–30%, tốn thêm ~20–40% token |
| `max` | như `parallel`, thêm rà soát chia 4 agent và GDD mỗi tab một agent | nhanh hơn ~30–40%, tốn thêm ~50–100% token |

Bước hỏi người dùng hoặc có điểm duyệt (01, 02, 06, 10; 17 khi chạy) luôn chạy ở phiên chính. Simulator luôn chạy các hồ sơ trên nhiều tiến trình (không tốn token). Phụ thuộc giữa các bước nằm trong `references/pipeline.yaml` (`after`).

Mỗi skill cũng gọi riêng được: `/idle:interview`, `/idle:arsenal`, `/idle:simulator`...

## Thư mục thiết kế

```
design/<slug>/
  README.md        đọc ở đây trước
  output/          kết quả cuối: gdd/, excel/GameData.xlsx, handoff/
  data/            nguồn sự thật: mọi bảng số CSV
  steps/           nháp từng bước, đánh số 01–15
  decisions.md     quyết định, số đề xuất chờ duyệt
  glossary.yaml    bảng tên
  .studio/         trạng thái nội bộ (state.json, nháp quyết định)
```

Thư mục tạo bằng bản ≤ 0.5.2 (bố cục cũ): chạy `python3 <plugin>/scripts/studio_state.py migrate` ở gốc repo game, hoặc `/idle:studio migrate`.

## 18 skill

| # | Skill | Chặng | Đầu ra chính |
| --- | --- | --- | --- |
| 00 | studio | điều phối | `README.md`, `decisions.md`, `.studio/state.json` |
| 01 | interview | A Định hướng | `steps/01_vision/answers.yaml`, `brief.md` |
| 02 | world-story | A | `steps/02_story/world.md`, `characters.csv`, `chapters.csv`, `dialog.csv`, `glossary.yaml` |
| 03 | core-loop | A | `steps/03_loop/core_loop.md`, `data/ContentsOpen.csv` |
| 04 | hero-system | B Nội dung | `data/HeroAxis.csv`, `output/excel/Heroes.xlsx` |
| 05 | arsenal | B | `data/{Weapon,Grade,Skill,Effect,Gacha}.csv`, `output/excel/Arsenal.xlsx` |
| 06 | formulas | C Con số | `steps/06_formulas/formulas.md`, `rules_ref.py`, `cases.json`, `data/Define.csv` |
| 07 | progression | C | `data/{WaveInfo,StageInfo,BossInfo,RebirthUpgradeInfo}.csv` |
| 08 | economy | C | `data/{Currency,Sources,Sinks,AdPlacement}.csv` |
| 09 | monetization | C | `data/{IAPPacks,ShopProduct,Pass,VipTiers}.csv` |
| 10 | simulator | D Kiểm chứng | `steps/10_sim/out/*`, `steps/10_sim/sim_report.md` |
| 11 | player-journey | D | `steps/11_journey/{journey.md,FTUE.csv,UnlockRules.csv,OnboardingFlow.csv,onboarding_check.md,StuckFixes.csv,OfferTriggers.csv}` |
| 12 | liveops | E Vận hành | `steps/12_liveops/LiveOpsCalendar.csv`, `data/MissionInfo.csv` |
| 13 | analytics | E | `steps/13_analytics/{kpi.md,events.csv,remote_config.csv,ab_tests.md}` |
| 14 | art-audio-brief | E | `steps/14_art/{art_bible.md,AssetList.csv,AudioList.csv,screens.md}` |
| 15 | design-review | F Đóng gói | `steps/15_review/review.md` |
| 16 | gdd-compile | F | `output/gdd/00–13`, `output/excel/GameData.xlsx` |
| 17 | harness-handoff | F | `output/handoff/{tech_spec.md,START_HERE.md,prompt_phaseN.md,pack/}` |

Điểm duyệt (skill dừng chờ bạn xác nhận): sau 01, sau 06, sau 10. Bước 17 (bàn giao) là tuỳ chọn: xong bước 16, studio hỏi có xuất ngay không; chọn để sau thì gõ `/idle:handoff` khi cần.

## Kiểu game

Câu đầu tiên của buổi phỏng vấn chọn kiểu game (`references/genres.yaml`):

| Kiểu | Ví dụ | Simulator |
| --- | --- | --- |
| `defense_shooter` (mặc định) | trạm bắn tự động, địch tiến theo wave, có thua | `scripts/default_model.py` |
| `resource_depletion` | chặt cây, đào mỏ; hết tài nguyên khu này thì sang khu mới; không có thua, có chuỗi chế biến tuỳ chọn | `scripts/depletion_model.py` |
| `hero_squad` | đội 5 anh hùng tự đánh qua stage; lên cấp bằng vàng và kinh nghiệm, triệu hồi, lên sao bằng bản trùng, rương AFK; không có Rebirth mặc định | `scripts/squad_model.py` |

Mỗi kiểu có bảng đổi thuật ngữ (kẻ địch → nút tài nguyên, vũ khí → dụng cụ...) và ghi chú theo từng skill (`references/genres/<kiểu>.md`). Thêm kiểu mới = thêm một mục trong `genres.yaml`, một file ghi chú và (nếu cần) một model; kiểu cũ không đổi.

## Bộ tham chiếu (tuỳ chọn)

Plugin không kèm dữ liệu của game nào. Nếu bạn có một **bộ tham chiếu** (công thức, hằng số, bảng số, ghi chú của một game mẫu đã phân tích), các skill sẽ lấy số từ bộ đó và ghi nguồn cho từng dòng. Không có thì mọi số là đề xuất và simulator kiểm chứng.

Bộ tham chiếu là một thư mục hoặc file zip có `ref.yaml` ở gốc:

```yaml
kind: idle_reference_pack
format: 1
name: "Tên game mẫu"
genre: defense_shooter          # kiểu game của bộ: id hoặc danh sách id trong references/genres.yaml
rules: rules.md                 # quy tắc riêng: thứ tự nguồn, cách ghi nguồn
notes_dir: skill_notes          # skill_notes/<skill>.md: chỉ dẫn cụ thể cho từng skill
glossary_seed: glossary.yaml    # thuật ngữ gốc cần đổi tên
model:
  rules_ref: model/rules_ref.py # công thức chạy được (giao kèo trong scripts/default_model.py)
  sim_config: sim.yaml          # giá trị nền cho simulator
tables: {constants: ..., weapon: ..., wave: ...}
columns: {wave: {enemy_count: <tên cột trong bảng gốc>, ...}}
originality: {banned_terms: [...], banned_regex: [...], label_columns: [...]}
```

Trỏ tới bộ: trả lời câu đầu tiên của buổi phỏng vấn, hoặc `/idle:studio ref <đường dẫn>`, hoặc biến môi trường `IDLE_REF`. Xem bộ đang dùng: `python3 scripts/ref.py show`.

Kiểm tra bộ trước khi dùng: `/idle:ref <đường dẫn>` (hoặc `python3 scripts/ref.py check <đường dẫn> --sim`). Lệnh kiểm bản kê, mọi đường dẫn, kiểu game, giao kèo của `rules_ref.py` với simulator (và tự chạy self-check của file), cột của các bảng, rồi chạy thử simulator 1 ngày; cuối cùng báo bộ dùng được cho bước nào.

### Không có bộ tham chiếu: bộ khởi đầu

Kiểu `defense_shooter` có bộ khởi đầu trong `starter/defense_shooter/`: `rules_ref.py`, bảng vũ khí (13 bậc) và wave (60 stage) với số PROPOSED, không lấy từ game nào, đã chỉnh để qua cổng mốc mặc định của simulator. Skill 06 chép nó làm điểm bắt đầu; simulator tự dùng nó cho phần game chưa có (in dòng `[sim] ...`). Kiểu `resource_depletion` và `hero_squad` không cần bộ riêng vì model đã có công thức mặc định; số mặc định trong `templates/sim/sim_config_depletion.yaml` và `sim_config_squad.yaml` cũng đã chỉnh để qua cổng mốc của file đó. Xem `starter/README.md`.

## Phỏng vấn (skill 01)

- Câu đầu hỏi bộ tham chiếu: có dùng không, đường dẫn, bám tới mức nào (giữ nguyên số / giữ khung / chỉ tham khảo), lấy phần nào.
- Vòng 0 xác nhận từng mục chuẩn studio (engine, nền tảng, hướng màn hình, offline, kiếm tiền phase 1, art, đội làm, phạm vi MVP), mỗi mục một câu riêng.
- Sáu vòng tiếp theo: fantasy và cảm xúc, gameplay, tiến trình, kiếm tiền, cốt truyện, thị trường và vận hành.
- Mỗi câu có lý do hỏi; câu con xuất hiện theo câu trả lời trước.
- Engine (Unity, Godot, web Three.js/Phaser/PixiJS, hoặc không gắn engine để Claude gợi ý) và phong cách art (3D, 2D, pixel, kèm kiểu con; hoặc để Claude gợi ý) luôn được hỏi, kể cả ở Hỏi nhanh.
- Hai chế độ: Hỏi sâu (khoảng 80 câu) và Hỏi nhanh (khoảng 45 câu lõi).
- Hỏi bằng ngôn ngữ người dùng đang viết: tiếng Việt (`references/interview.yaml`) hoặc tiếng Anh (`references/interview.en.yaml`).
- Sửa chuẩn studio trong `references/studio_defaults.yaml`, sửa câu hỏi trong `references/interview.yaml` (và bản tiếng Anh; `python3 scripts/check_i18n.py` kiểm hai file cùng cấu trúc).

## Script (`scripts/`)

| Script | Việc |
| --- | --- |
| `studio_state.py` | init / status / next / ready / mode / done / approve / reset / decisions; hash đầu vào để biết bước lỗi thời; khoá file để nhiều agent ghi cùng lúc; gộp nháp `.studio/decisions/<skill>.md` |
| `validate.py` | kiểm CSV theo `templates/schemas.yaml`: cột, kiểu, khoảng, khóa, khóa ngoại, tỉ lệ gacha |
| `export_xlsx.py` | CSV → `output/excel/*.xlsx` (dòng đề xuất chưa chốt tô vàng); `--all-in-one` ra `GameData.xlsx` |
| `import_xlsx.py` | Excel đã sửa → CSV, in khác biệt trước khi `--write` |
| `originality_scan.py` | quét tên, thương hiệu và key asset của game tham chiếu (theo `ref.yaml` và glossary) |
| `ref.py` | trỏ, xem, đọc bộ tham chiếu; `ref.py starter` in bộ khởi đầu; `ref.py check` kiểm một bộ (`ref_check.py`) |
| `sim_html.py` | kết quả simulator → một trang HTML (chạy offline, sáng/tối, đọc được trên điện thoại) để xem hoặc đăng cho đội |
| `sim_diff.py` | `snapshot` / `compare` / `run`: so kết quả simulator trước/sau một thay đổi, liệt kê bước cần chạy lại (lệnh `/idle:diff`) |
| `onboarding_check.py` | kiểm `UnlockRules.csv` và `OnboardingFlow.csv` của bước 11: kiểm tĩnh biểu thức và luồng, rồi chạy lại model sim theo hồ sơ qua mọi nhánh lựa chọn; ghi `onboarding_check.md` (sơ đồ mermaid) và `.json` |
| `playground.py` | trang HTML một file để chơi thử thiết kế: màn đánh có DPS/HP/boss, nâng cấp, rút/gộp, Rebirth, offline, tốc độ ×1–×1000, biểu đồ, thanh trượt chỉnh hệ số và xuất ra; chạy kịch bản tân thủ ngay trên trang (lệnh `/idle:playground`) |
| `check_i18n.py` | kiểm `interview.en.yaml` cùng cấu trúc với `interview.yaml` |
| `sim_core.py` + `default_model.py` | simulator tiến trình 30 ngày, nhiều hồ sơ người chơi, mốc, điểm kẹt, cổng sai lệch ±20%; công thức của game cắm vào qua `rules_ref.py` |

## Kiểm thử

- Script: `python3 -m unittest discover tests` (hoặc `pytest tests`). Kiểm `studio_state` (init, done, duyệt, lỗi thời, bước tuỳ chọn, gộp nháp, migrate), `validate`/`export_xlsx`/`import_xlsx`/`originality_scan`, `ref.py check`, simulator cả hai kiểu game không có bộ tham chiếu (qua cổng mốc mặc định), chạy song song cho cùng kết quả với tuần tự.
- Hành vi skill: `claude plugin eval .` chạy các ca trong `evals/` (cấu trúc thư mục thiết kế, bước bàn giao tuỳ chọn, simulator không có bộ tham chiếu, chặn chép game khác, kiểm bộ tham chiếu hỏng). Ca `ref-check` cần `--scaffold --allow-tools Bash` (và máy có sandbox cho shell, ví dụ bubblewrap trên Linux). Mỗi lần chạy tốn tiền API theo tài khoản của bạn; dùng `--case <tên> --runs 1` khi chỉ sửa một skill.

## Thư mục

- `skills/<tên>/SKILL.md`: 18 skill.
- `commands/`: lệnh `/idle:handoff`, `/idle:ref`, `/idle:diff`, `/idle:playground`.
- `starter/`: bộ khởi đầu theo kiểu game.
- `tests/`, `evals/`: kiểm thử script và kiểm thử hành vi skill.
- `references/`: quy tắc chung, thứ tự các bước (`pipeline.yaml`), bộ câu hỏi phỏng vấn, chuẩn studio, nguyên tắc thiết kế, khung GDD, mẫu prompt bàn giao.
- `templates/`: schema các bảng, khung thư mục thiết kế, cấu hình simulator, mẫu kịch bản mở khoá và tân thủ (`templates/onboarding/`).

## Giới hạn đã biết

- Model simulator mặc định có vài chỗ xấp xỉ, đánh dấu `PROPOSED`; skill 10 thay bằng công thức của game.
- Simulator dùng float của Python, tràn quanh 1e308. Hồ sơ nào tràn được ghi trong `summary.json` (`overflow_profiles`).

## Thay đổi

- **0.8.0**:
  - Kịch bản mở khoá và tân thủ (bước 11): bảng `UnlockRules` (tính năng mở khi nào, UI trước khi mở, lý do cốt truyện) và `OnboardingFlow` (máy trạng thái: lời thoại, chỉ tay, chặn, bắt buộc chọn A/B, quà, mở khoá, xử lý khi thoát giữa chừng), mẫu trong `templates/onboarding/`.
  - `onboarding_check.py`: kiểm tĩnh biểu thức và luồng, rồi chạy lại model sim qua mọi nhánh lựa chọn: tính năng không mở, mở mà lâu không dùng, model cho dùng trước khi mở, bước kẹt, chặn quá lâu, lệch ContentsOpen; sơ đồ mermaid cho GDD.
  - `/idle:playground`: trang chơi thử một file cho mọi kiểu game (bảng tính sẵn bằng công thức thật), có thanh trượt chỉnh số và chạy kịch bản tân thủ trên trang.
  - Không có bộ tham chiếu: phỏng vấn hỏi dùng bộ khởi đầu, RE một game tương tự bằng REA (`ref.py rea-status`, `rea-request`), hoặc trỏ tới bộ đã có. Chuẩn bộ tham chiếu `references/ref_pack_spec.md` và khung `templates/ref_pack/` để REA xuất đúng định dạng.
  - Schema có `enum` (kiểm trong validate, dropdown trong Excel).
- **0.7.0**:
  - Bộ khởi đầu `starter/defense_shooter/` (rules_ref.py, bảng vũ khí và wave, số PROPOSED đã chỉnh): simulator chạy được khi chưa có bộ tham chiếu; số mặc định của kiểu cạn tài nguyên cũng đã chỉnh để qua cổng mốc.
  - Kiểu game mới `hero_squad` (đội anh hùng, triệu hồi, lên sao, rương AFK) với model simulator riêng.
  - `/idle:ref`: kiểm tra bộ tham chiếu (bản kê, đường dẫn, giao kèo rules_ref, cột bảng, chạy thử sim).
  - `/idle:diff`: so simulator trước/sau một thay đổi; `sim_html.py`: trang kết quả simulator để chia sẻ.
  - Excel xuất ra có bộ lọc, định dạng số, dropdown khoá ngoại, mục lục, `_Curves` (tên ô theo Define) và `_Rates` (tổng tỉ lệ gacha bằng công thức).
  - Phỏng vấn và README có bản tiếng Anh.
  - Khoá `.studio/.lock` có thời gian chờ (`IDLE_LOCK_TIMEOUT`, mặc định 120 s) và báo tiến trình đang giữ.
  - Bộ test script (`tests/`) và ca kiểm thử hành vi skill (`evals/`).
- **0.6.1**: bước 17 (gói bàn giao) thành tuỳ chọn: hỏi sau khi xong 16, xuất sau bằng `/idle:handoff`; `studio_state.py skip`.
- **0.6.0**: tổ chức lại thư mục thiết kế: `output/` (GDD, Excel, bàn giao), `data/`, `steps/01–15`, `.studio/`; `README.md` trong thư mục thiết kế; lệnh `migrate` cho thư mục cũ.
- **0.5.2**: luôn hỏi engine và phong cách art với danh sách lựa chọn (Unity, Godot, web, không gắn engine; 3D, 2D, pixel và kiểu con); Claude gợi ý khi người dùng chưa chốt; nền tảng thêm Web và PC.
- **0.5.1**: `ref.yaml` có `genre` (một kiểu hoặc danh sách); bộ khác kiểu game chỉ dùng để tham khảo; simulator cạn tài nguyên tự nạp `model.rules_ref` của bộ cùng kiểu.
- **0.5.0**: thêm kiểu game `resource_depletion` (chặt, đào, hết khu sang khu mới) với model simulator riêng; câu phỏng vấn "Kiểu game" và các câu con; kiểu bắn phòng thủ giữ nguyên làm mặc định.
- **0.4.0**: chạy song song bằng subagent (chế độ `parallel`, `max`, có cảnh báo chi phí khi bắt đầu); `pipeline.yaml` có `after`; `studio_state.py ready`, `mode`, khoá file, nháp decisions theo bước; simulator chạy các hồ sơ song song.
- **0.3.0**: tách dữ liệu tham chiếu khỏi plugin; skill đọc bộ tham chiếu qua `ref.yaml` (`scripts/ref.py`); phỏng vấn hỏi bộ tham chiếu ngay câu đầu.
- **0.2.0**: phỏng vấn sâu hơn, vòng 0 hỏi riêng từng mục chuẩn studio, thêm câu con, lý do hỏi, chế độ Hỏi sâu / Hỏi nhanh.
- **0.1.0**: bản đầu, 18 skill.
