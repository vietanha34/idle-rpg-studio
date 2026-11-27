---
name: arsenal
description: Xây kho vũ khí cho game Idle RPG: bậc, loại đạn, chỉ số, skill và hiệu ứng, tỉ lệ rút, gộp, bảo đảm, xuất sheet Excel Arsenal (Weapon, Grade, Skill, Effect, Gacha). Dùng ở bước 05 hoặc khi thêm/sửa vũ khí, skill, hiệu ứng.
---

# 05 · arsenal: kho vũ khí, skill, hiệu ứng

`$ROOT` = hai cấp trên thư mục file này. `$D` = thư mục thiết kế hiện tại. `$REF` = bộ tham chiếu (`python3 $ROOT/scripts/ref.py path`; trống = không dùng; xem `rules.md` §1).

## Đọc trước

- `$ROOT/references/rules.md`, `$ROOT/references/handbook.md` (khối 4).
- `$D/steps/01_vision/answers.yaml` (`progression.weapon_acquire`, `progression.grade_count`, `progression.weapon_identity`, `fantasy.core_feeling`), `$D/steps/02_story/world.md`, `$D/glossary.yaml`.
- Bộ tham chiếu (nếu có): ghi chú `python3 $ROOT/scripts/ref.py note arsenal` và các file ghi chú đó chỉ tới.

## Các bước

1. **Khung**: số bậc, số loại đạn, số vũ khí mỗi bậc, chỉ số `atk_damage`, `atk_speed`, `atk_boss` từng khẩu, tham số theo bậc, giá rút, bảo đảm lần gộp đầu.
   - Có bộ tham chiếu và `reference.borrow` gồm vũ khí: chép từ `tables.weapon` và các bảng ghi chú chỉ tới, `_source` từng dòng (đổi tên cột theo `columns.weapon` của `ref.yaml`).
   - Không có: đề xuất khung theo `progression.grade_count`, chỉ số theo đường cong mũ (DPS bậc sau ≈ ×1,5–×2 bậc trước), mọi dòng PROPOSED.
2. **Đặt tên và tạo hình**: mỗi loại đạn một tên theo glossary; mỗi khẩu một tên, mô tả 1 câu, `art_key` dạng `wpn_<loại>_<bậc>_<n>`, gợi ý tạo hình theo `production.art_style`. Tên nhất quán theo dòng (một loại đạn = một "họ" vũ khí đổi hình qua các bậc).
3. **Skill và hiệu ứng**:
   - Hiệu ứng có trong bộ tham chiếu (nảy, xuyên, nổ, laser, tên lửa...) chép đúng số và nguồn.
   - Hiệu ứng mới (cháy, làm chậm, tách đạn...) là PROPOSED: ghi `trigger`, `chance_pct`, `cooldown_s`, `value_base`, `value_per_level`, `stack_rule`, `cap` và lý do; đưa vào `decisions.md`.
   - Mỗi hiệu ứng có `vfx_hint` và `sfx_hint` để skill 14 dùng.
4. **Gacha**: `data/Gacha.csv` một dòng mỗi pool (thường, quảng cáo, tuần...): giá, tiền, `rates` dạng `grade:pct;...` cộng 100, bảo đảm, pity. Có bộ tham chiếu thì chép luật của bộ.
5. **Ghi** `data/Grade.csv`, `Weapon.csv`, `Skill.csv`, `Effect.csv`, `Gacha.csv` theo schema; `steps/05_arsenal/arsenal.md`: bảng tóm tắt theo bậc, DPS và DPS boss mỗi bậc (🔵 = atk / speed), quy luật cân bằng, luật gộp.
6. Chạy `python3 $ROOT/scripts/validate.py --table Grade Weapon Skill Effect Gacha`. Có bộ tham chiếu: mỗi dòng Weapon có `_source` trỏ bảng của bộ phải có `atk_damage`, `atk_speed`, `atk_boss` bằng đúng bảng gốc (viết đoạn Python ngắn so cột, in dòng lệch).
7. `python3 $ROOT/scripts/originality_scan.py --path $D/data $D/steps/05_arsenal`, `python3 $ROOT/scripts/export_xlsx.py --book Arsenal`, `python3 $ROOT/scripts/studio_state.py done arsenal`.

## Đầu ra

`$D/data/{Grade,Weapon,Skill,Effect,Gacha}.csv`, `$D/steps/05_arsenal/arsenal.md`, `$D/output/excel/Arsenal.xlsx` (sheet Weapon, Grade, Skill, Effect, Gacha; dòng PROPOSED tô vàng).

## Cổng

validate không ERROR; tỉ lệ rút cộng 100; số lấy từ bộ tham chiếu khớp bản gốc; originality_scan không ERROR.
