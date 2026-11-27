# Đặc tả bộ tham chiếu (kind `idle_reference_pack`, format 1)

File này là chuẩn đầu ra của một bộ tham chiếu. Ai tạo bộ (người dùng, hoặc plugin REA khi reverse engineering một game tương tự) đều xuất theo chuẩn này. Plugin đọc bộ qua `scripts/ref.py` và kiểm bằng `scripts/ref_check.py` (`/idle:ref check`).

Khung trống theo chuẩn: `templates/ref_pack/`. Mẫu yêu cầu giao cho REA: `templates/ref_pack/REA_REQUEST.md` (điền sẵn bằng `ref.py rea-request`). Cấu hình REA (repo, lệnh cài, tên skill, MCP server): `references/rea.yaml`; kiểm đã cài chưa bằng `ref.py rea-status`.

## 0. Ràng buộc

- Bộ tham chiếu là **private**. Không commit bộ, hay bất kỳ phần nào của nó (số, công thức, tên, ghi chú RE), vào repo công khai, kể cả repo plugin này và repo game.
- Bộ chỉ để lấy cấu trúc và cảm giác số. Game thiết kế từ bộ vẫn phải nguyên bản (`references/rules.md` §4): không lấy tên, nhân vật, art, lời thoại, chữ hiển thị của game mẫu.
- Mọi tên riêng của game mẫu phải nằm trong `originality.banned_terms` để `originality_scan.py` chặn.

## 1. Tiêu chí "đạt"

Bộ đạt chuẩn khi lệnh sau không có dòng `ERR` (thoát 0):

```bash
python3 <plugin>/scripts/ref.py check <thư mục bộ> --sim
```

`--sim` chạy thử simulator 1 ngày với hồ sơ `f2p_active` bằng `rules_ref.py` và bảng của bộ. `WARN` không làm hỏng, nhưng nên sửa (nhất là thiếu `originality.banned_terms`).

## 2. Cấu trúc thư mục

```
<pack>/
  ref.yaml              bản kê (bắt buộc, ở gốc; zip được phép có một thư mục bọc)
  rules.md              quy tắc riêng của bộ: thứ tự nguồn, cách ghi nguồn, nhãn tin cậy
  glossary_seed.yaml    thuật ngữ gốc -> khái niệm chung (tuỳ chọn)
  model/
    rules_ref.py        công thức chạy được cho simulator (giao kèo §4)
    cases.json          ca kiểm số (§5)
    sim_config.yaml     giá trị nền cho simulator (tuỳ chọn)
    oracle.py           công thức tham chiếu không chạy trong sim (tuỳ chọn, thay rules_ref khi kiểu game không cần)
  tables/
    weapon.csv          bảng vũ khí (§6)
    wave.csv            bảng wave / stage (§6)
    ...                 bảng khác (gacha, shop, nhiệm vụ) tuỳ game
  notes/
    <skill>.md          ghi chú cho từng skill (§7), tên file trùng tên thư mục trong skills/
  data/                 bảng config gốc đã xuất (tuỳ chọn, khai trong data_dirs)
```

Tên thư mục con là gợi ý. Plugin chỉ đọc đường dẫn khai trong `ref.yaml` (tương đối với thư mục chứa `ref.yaml`).

## 3. `ref.yaml`

| Khoá | Bắt buộc | Nghĩa |
| --- | --- | --- |
| `kind` | có | `idle_reference_pack` (bộ khởi đầu của plugin dùng `idle_starter_pack`) |
| `format` | có | `1` |
| `name` | nên | tên bộ (tên giả hoặc mã nội bộ, ví dụ "Game X 1.4") |
| `description` | nên | một câu mô tả game mẫu và phiên bản đã phân tích |
| `genre` | nên | id trong `references/genres.yaml` (`defense_shooter`, `resource_depletion`, `hero_squad`) hoặc danh sách id; thiếu = `defense_shooter` |
| `rules` | nên | đường dẫn `rules.md` của bộ |
| `notes_dir` | nên | thư mục ghi chú theo skill |
| `glossary_seed` | không | YAML thuật ngữ gốc |
| `handbook`, `prompt_template`, `start_here` | không | tài liệu thêm (khung prompt cho skill 17, điểm bắt đầu đọc) |
| `data_dirs` | không | danh sách thư mục bảng config gốc; `originality_scan` quét cột nhãn ở đây |
| `model.rules_ref` | theo kiểu | file Python chạy được, giao kèo §4 |
| `model.cases` | nên | `cases.json` (§5) |
| `model.sim_config` | không | YAML giá trị nền, ghép dưới `sim_config.yaml` của game |
| `model.oracle` | không | file Python có self-check; dùng khi không có `rules_ref` |
| `model.formulas` | không | tài liệu công thức (markdown) |
| `model.api` | không | đổi tên: `{tên chuẩn: tên trong rules_ref}` khi file dùng tên khác |
| `model.state_keys` | không | đổi khoá state: `{hard: ..., rebirth_cur: ...}` |
| `tables.<bảng>` | theo kiểu | đường dẫn CSV, ví dụ `tables.weapon`, `tables.wave` |
| `columns.<bảng>` | không | đổi tên cột: `{tên chuẩn: tên trong CSV}` |
| `originality.banned_terms` | nên | tên riêng của game mẫu (tên game, nhân vật, vật phẩm, tiền tệ) |
| `originality.banned_regex` | không | regex chặn thêm |
| `originality.label_columns` | không | tiền tố cột chứa chữ hiển thị trong bảng ở `data_dirs` |
| `originality.source_patterns` | không | regex cho chỗ được phép có tên gốc (ngoài `_source`, `nguồn:`) |
| `rea` | không | thông tin tạo bộ: `{tool, game_version, apk_sha256, date}` |

Đường dẫn khai mà không tồn tại là `ERR`.

## 4. Giao kèo `rules_ref.py` theo kiểu game

`ref_check.py` nạp file trong tiến trình con và kiểm tên (bảng `CONTRACT` và `HOOKS`). Chạy `python3 rules_ref.py` phải thoát 0 (self-check, thường là kiểm `cases.json`).

### `defense_shooter` (model `scripts/default_model.py`)

Bắt buộc đủ (thiếu là `ERR`; đổi tên qua `model.api`):

- State: `new_state()` trả dict có `stage`, `level`, `stage_value_max`, `rebirth_stage_value_max`, `rebirth_count`, `money`, `hard`, `rebirth_cur`, `inventory` (list, `None` là ô trống), `collected` (set), `upgrades` (`{Power, AtkSpeed, Money}`). Khoá `hard`, `rebirth_cur` đổi tên qua `model.state_keys`.
- Số học: `sig(x, digits)`.
- Stage: `levels_of(stage)`, `stage_health(stage)`, `boss_health(stage)`, `stage_money(stage)`, `on_win(state)`, `on_fail(state)`, hằng `STAGE_CLEAR_DELAY` (giây).
- Nâng cấp trong lượt: `buy_all_affordable(state)`.
- Vũ khí: `draw(state, rng)`, `merge(state, slot1, slot2, rng)`, `grade_of(gun)`, `draw_cost` (số: tiền cứng mỗi lượt rút).
- Rebirth: `rebirth_price(track, lv)`, `rebirth_value(track, lv)`, `rebirth_gain(reached)`, `do_rebirth(state)`.
- Mở tính năng: `is_open(name, state)`, `open_value(name)`, hằng `CONTENTS_OPEN` (`{"Rebirth": (stage, level), "Draw": (stage, level)}`, đếm từ 1).
- Offline: `offline_time_per_clear(combat_time, boss_entry_time)`, `offline_run(state, absent_s, time_per_clear, money_per_clear)`.

Tuỳ chọn: `FAIL_MONEY_SHARE` (0..1). Mẫu đầy đủ: `starter/defense_shooter/rules_ref.py`; khung: `templates/ref_pack/model/rules_ref.py`.

### `resource_depletion` (model `scripts/depletion_model.py`)

Không có hàm bắt buộc. Hàm nào có thì thay công thức mặc định: `node_hp`, `node_value`, `upgrade_cost`, `upgrade_value`, `worker_cost`, `rebirth_gain`, `rebirth_price`, `rebirth_value`, `tool_mult`, `chain_rate`. Tham số khác đặt trong khối `depletion:` của `model.sim_config` (xem `templates/sim/sim_config_depletion.yaml`).

### `hero_squad` (model `scripts/squad_model.py`)

Không có hàm bắt buộc. Hàm thay được: `stage_power`, `stage_reward`, `level_cost`, `level_cap`, `hero_power`, `star_cost`, `summon_rarity`. Tham số khác đặt trong khối `squad:` của `model.sim_config` (xem `templates/sim/sim_config_squad.yaml`).

Chữ ký từng hàm: docstring và hàm `_<tên>` cùng tên trong model của kiểu.

### Quy ước trong file

- Mỗi hằng, mỗi hàm có comment nguồn và nhãn tin cậy (§8), ví dụ `HP_GROWTH = 3.09  # [V] RE: StageData.cs:GetHp`.
- Không đọc file ngoài thư mục bộ, không gọi mạng. Chỉ dùng thư viện chuẩn của Python.
- Có `run_case(case)` và khối `if __name__ == "__main__":` chạy `cases.json`, in `PASS`/`FAIL` từng ca, thoát 1 nếu có ca `FAIL`.

## 5. `cases.json`

Danh sách ca kiểm, mỗi ca là một lời gọi hàm trong `rules_ref.py` với kết quả lấy từ game gốc (log, debug, tính tay theo code gốc):

```json
[
  {"name": "HP stage 10", "fn": "stage_health", "args": [9], "expect": 30450.2, "tol": 1e-6,
   "_source": "RE: StageData.cs:GetHp, đối chiếu log lượt chơi"}
]
```

- `fn`: tên hàm; `args`: danh sách đối số; `expect`: số (so theo `tol` tương đối, mặc định `1e-9`) hoặc giá trị bất kỳ (so bằng).
- `_source` bắt buộc với bộ do REA xuất. Nên có ít nhất một ca cho mỗi hàm stage, nâng cấp, Rebirth.
- `[]` hợp lệ nhưng không chứng minh gì.

## 6. Bảng CSV

UTF-8, có dòng tiêu đề, một cột `_source` ở cuối. Cột bắt buộc (`ref_check.COLUMNS`; tên khác thì khai trong `columns.<bảng>`):

| Bảng | Cột bắt buộc | Nghĩa |
| --- | --- | --- |
| `weapon` | `id`, `atk_damage`, `atk_speed` | `id` khớp `grade_of` (mẫu: `grade · số mẫu + variant`); sát thương mỗi phát; giây giữa hai phát |
| `wave` | `stage`, `level`, `wave_count`, `wave_duration`, `enemy_count`, `enemy_hp_mul`, `enemy_money_mul`, `boss_hp_mul` | stage, level đếm từ 1; `wave_duration` theo 1/100 giây; hệ số theo % (100 = ×1) |

Nên thêm `grade`, `variant` cho `weapon`. Bảng khác (gacha, shop, nhiệm vụ, lịch mở) khai thêm trong `tables` với tên tự chọn; plugin chỉ kiểm cột của hai bảng trên. Giá trị là số thô như trong config gốc; không làm tròn, không đổi đơn vị mà không ghi.

## 7. Ghi chú theo skill (`notes_dir/<skill>.md`)

Tên file trùng tên skill trong `skills/` (sai tên là `WARN`): `interview`, `core-loop`, `arsenal`, `hero-system`, `progression`, `formulas`, `economy`, `monetization`, `liveops`, `simulator`, `analytics`... Mỗi file nói về **dữ liệu của game mẫu**, không nói về quy trình:

- Cơ chế đã thấy trong code (thứ tự tính, làm tròn, điều kiện mở).
- Bảng và cột liên quan, file nguồn.
- Số nên giữ nguyên, số nghi ngờ.
- Chỗ chưa RE được (để skill ghi PROPOSED).

`rules.md` của bộ nêu thứ tự ưu tiên nguồn (code > bảng config > log > suy luận) và định dạng `_source`.

## 8. Nguồn và mức tin cậy

Mỗi số (hằng, ô CSV, ca kiểm) có nguồn. Định dạng `_source`:

- `RE: <file>:<hàm>` cho số đọc trong code, ví dụ `RE: GameRules.cs:GetUpgradePrice`.
- `RE: <bảng config>:<cột>:<dòng>` cho số trong bảng gốc.
- `RE: log <mô tả>` cho số đo khi chạy game.
- `INFERRED: <cách suy>` cho số suy ra.

Nhãn tin cậy (bộ dùng nhãn riêng theo `references/rules.md` §3):

| Nhãn | Nghĩa |
| --- | --- |
| `[V]` | đã kiểm trong code gốc: đọc thấy và có ca trong `cases.json` khớp |
| `[S]` | đọc từ code một lần, chưa có ca kiểm |
| `[D]` | lấy từ bảng config gốc |
| `[I]` | suy ra (fit đường cong, đoán từ hành vi); skill dùng sẽ ghi D-entry |

Không có nhãn `[P]` trong bộ tham chiếu: số đề xuất thuộc về thiết kế, không thuộc về bộ.
