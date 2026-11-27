---
name: hero-system
description: Thiết kế lớp nhân vật nhiều trục (đơn vị bắn, skin, tượng, pet hoặc tương đương) cho game Idle RPG với cách gộp nhân/cộng rõ ràng, xuất bảng HeroAxis, Pet, Skin. Dùng ở bước 04.
---

# 04 · hero-system: lớp nhân vật nhiều trục

`$ROOT` = hai cấp trên thư mục file này. `$D` = thư mục thiết kế hiện tại. `$REF` = bộ tham chiếu (`python3 $ROOT/scripts/ref.py path`; trống = không dùng; xem `rules.md` §1).

## Đọc trước

- `$ROOT/references/rules.md`, `$ROOT/references/handbook.md` (khối 3).
- `$D/steps/01_vision/answers.yaml` (`progression.power_source`, `story.companions_gameplay`), `$D/steps/02_story/characters.csv`, `$D/steps/03_loop/core_loop.md`, `$D/data/ContentsOpen.csv`, `$D/glossary.yaml`.
- Bộ tham chiếu (nếu có): ghi chú `python3 $ROOT/scripts/ref.py note hero-system` và các file ghi chú đó chỉ tới.

## Các bước

1. **Chọn trục**: liệt kê các nguồn sức mạnh có thể có (bậc vũ khí, nâng cấp chính, Rebirth, skin, tượng, relic, card, buff...; có bộ tham chiếu thì lấy danh sách của bộ), chọn những trục game này có ở phase 1 và phase sau. Mỗi trục ánh xạ sang tên game (glossary) và nhân vật trong `characters.csv` (ví dụ đồng đội = pet).
2. **Cách gộp**: mỗi trục ghi `combine` = `mul` hoặc `add` (thường sát thương nhân, tốc độ cộng). Có bộ tham chiếu thì đúng như chuỗi của bộ, không tự đổi.
3. **Bảng** (schema trong `$ROOT/templates/schemas.yaml`; bảng chưa có schema thì thêm schema trước):
   - `data/HeroAxis.csv`: một dòng mỗi trục (`ref_axis` = trục tương ứng trong bộ nếu có).
   - `data/PetInfo.csv`, `data/SkinInfo.csv`, ... (nếu có trong phạm vi): có bộ tham chiếu thì giữ số và số dòng của bảng tương ứng, thay tên và key asset bằng tên game, `_source` từng dòng; không có thì PROPOSED.
4. **Ghi chú** `steps/04_heroes/heroes.md`: mỗi trục: vai trò, mở ở đâu, nguồn có được, tiêu tiền gì, kỳ vọng tỉ trọng sức mạnh ngày 1/3/7.
5. Kiểm sơ bộ tỉ trọng: không trục nào dự kiến chiếm > 60% sức mạnh sau ngày 3 (handbook, ngưỡng cảnh báo). Skill 10 sẽ đo thật.
6. `python3 $ROOT/scripts/validate.py`, `python3 $ROOT/scripts/originality_scan.py --path $D/data $D/steps/04_heroes`, `python3 $ROOT/scripts/export_xlsx.py --book Heroes`, rồi `python3 $ROOT/scripts/studio_state.py done hero-system`.

## Đầu ra

`$D/data/HeroAxis.csv` (+ Pet/Skin nếu trong phạm vi), `$D/steps/04_heroes/heroes.md`, `$D/output/excel/Heroes.xlsx`.

## Cổng

Mỗi trục có nguồn hoặc PROPOSED đã ghi vào decisions.md; validate không ERROR.
