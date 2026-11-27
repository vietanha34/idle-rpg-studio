---
name: progression
description: Sinh bảng stage, wave, boss, nâng cấp Rebirth và thiết kế các chế độ phụ cho game Idle RPG từ công thức đã duyệt. Dùng ở bước 07 hoặc khi đổi độ dài, độ khó, Rebirth, chế độ phụ.
---

# 07 · progression: stage, boss, Rebirth, chế độ

`$ROOT` = hai cấp trên thư mục file này. `$D` = thư mục thiết kế hiện tại. `$REF` = bộ tham chiếu (`python3 $ROOT/scripts/ref.py path`; trống = không dùng; xem `rules.md` §1).

## Đọc trước

- `$ROOT/references/rules.md`; `$D/steps/06_formulas/formulas.md`, `rules_ref.py`; `$D/data/Define.csv`, `ContentsOpen.csv`; `$D/steps/02_story/chapters.csv`; `$D/glossary.yaml`; `$D/steps/01_vision/answers.yaml` (`progression.*`, `gameplay.*`).
- Bộ tham chiếu (nếu có): ghi chú `python3 $ROOT/scripts/ref.py note progression` và các file ghi chú đó chỉ tới.

## Các bước

1. **Bảng wave** (`data/WaveInfo.csv`, schema `WaveInfo`): có bộ tham chiếu thì chép số của `tables.wave` (cùng số dòng), đổi tên cột theo `columns.wave` của `ref.yaml`, `_source` từng dòng; không có thì sinh theo công thức đã duyệt, PROPOSED.
2. **Bảng stage** (`data/StageInfo.csv`): sinh bằng script Python gọi `rules_ref.py` của game (không tính tay): mỗi n từ 0 tới stage cuối của bản ra mắt (theo `chapters.csv`): `hp_total`, `money_total`, `boss_id`, `boss_hp`, `chapter`. Chỗ còn xấp xỉ ghi rõ cách xấp xỉ và đưa vào `decisions.md`. Lưu script vào `steps/07_progression/gen_stages.py` để chạy lại.
3. **Boss**: mỗi chương một boss (từ `characters.csv`), HP theo công thức boss, hành vi; boss có cơ chế riêng không có nguồn → PROPOSED.
4. **Rebirth**: `data/RebirthUpgradeInfo.csv` (các tuyến nâng cấp vĩnh viễn, đổi tên theo glossary); luật mở, phần thưởng, những gì giữ lại theo `progression.rebirth_keep`; Fever chỉ khi `gameplay.fever` = có. Ghi nguồn.
5. **Chế độ phụ** (`steps/07_progression/modes.md`): mỗi chế độ trong `gameplay.side_modes_phase1`: luật, công thức HP/thưởng, mốc mở, phần thưởng, giới hạn ngày.
6. **Lùi level, thua, offline**: luật thua theo `gameplay.lose_condition`, lùi bao nhiêu level, cách tính offline (trần giờ theo `gameplay.offline_cap_hours`).
7. `python3 $ROOT/scripts/validate.py`, `python3 $ROOT/scripts/export_xlsx.py --book Progression`, `python3 $ROOT/scripts/studio_state.py done progression`.

## Đầu ra

`$D/data/WaveInfo.csv`, `StageInfo.csv`, `BossInfo.csv`, `RebirthUpgradeInfo.csv`; `$D/steps/07_progression/progression.md`, `modes.md`, `gen_stages.py`; `$D/output/excel/Progression.xlsx`.

## Cổng

`gen_stages.py` tái tạo đúng `StageInfo.csv`; mỗi stage thuộc một chương; validate không ERROR.
