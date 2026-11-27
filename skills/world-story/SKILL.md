---
name: world-story
description: Tự dựng thế giới, nhân vật, cốt truyện chia chương và lời thoại FTUE/boss cho một game Idle RPG nguyên bản từ answers.yaml, kèm bảng đổi tên glossary. Dùng ở bước 02 hoặc khi cần viết lại cốt truyện, thêm nhân vật, thêm chương.
---

# 02 · world-story: thế giới, nhân vật, cốt truyện

`$ROOT` = hai cấp trên thư mục file này. `$D` = thư mục thiết kế hiện tại. `$REF` = bộ tham chiếu (`python3 $ROOT/scripts/ref.py path`; trống = không dùng; xem `rules.md` §1).

## Đọc trước

- `$ROOT/references/rules.md` (mục 4 nguyên bản), `$D/steps/01_vision/answers.yaml`, `$D/steps/01_vision/brief.md`, `$D/glossary.yaml`.
- Bộ tham chiếu (nếu có): ghi chú `python3 $ROOT/scripts/ref.py note world-story` và các file ghi chú đó chỉ tới.
- Có bộ tham chiếu: `glossary_seed` của bộ (`ref.py get glossary_seed`): các khái niệm cần đặt tên; `tables.contents_open` và ghi chú của bộ để biết số stage, các mốc mở tính năng mà cốt truyện phải dẫn.

## Các bước

1. **Ba concept**: viết 3 concept, mỗi concept một đoạn 4–6 câu: bối cảnh, nhân vật chính, kẻ thù, lý do người chơi chiến đấu mãi (vòng lặp idle), cách giải thích Rebirth trong truyện. Ba concept phải khác nhau rõ về giọng hoặc bối cảnh. Hỏi người dùng chọn (có thể ghép).
2. **Thế giới** (`world.md`): bối cảnh, địa lý theo vùng (mỗi vùng = một nhóm chương), phe phái, công nghệ/phép thuật giải thích vũ khí và nâng cấp, lý do có tiền mềm, tiền cứng, tiền Rebirth, giọng kể và 5 quy tắc giọng văn.
3. **Glossary**: có bộ tham chiếu và `terms` còn là danh sách khái niệm chung → chép `glossary_seed` của bộ vào `$D/glossary.yaml` trước. Điền cột phải cho mọi thuật ngữ (kẻ địch thường, boss, thứ được bảo vệ, đơn vị bắn, ba loại tiền, Rebirth, các nâng cấp chính và nâng cấp Rebirth, loại đạn, bậc, skin, tượng, pet...). Tên ngắn, dễ đọc trên nút bấm, không trùng tên game khác đã biết.
4. **Nhân vật** (`characters.csv`, schema `characters` trong `$ROOT/templates/schemas.yaml`): nhân vật chính, 3–6 đồng đội (mỗi người gắn một tính năng gameplay: pet, skin, cửa hàng, nhiệm vụ...), 1 phản diện chính, boss của từng vùng. Mỗi người: vai, tính cách, câu cửa miệng, gợi ý art theo `production.art_style`.
5. **Chương** (`chapters.csv`): số chương theo `progression.chapters_at_launch`. Mỗi chương: dải stage, boss, tính năng mở trong chương (lấy từ mốc mở của bộ tham chiếu nếu có, đổi tên theo glossary; không có thì đề xuất theo "Mục tiêu nhịp" của handbook), tóm tắt 2–3 câu. Mỗi tính năng mới có một lý do trong truyện.
6. **Lời thoại** (`dialog.csv`): lời thoại cho từng bước FTUE (khung bước lấy từ ghi chú của bộ nếu có, không thì: nâng cấp → chế độ phụ đầu → mở vũ khí → rút → gộp → Rebirth → thêm đơn vị → xong), mở đầu và kết thúc mỗi chương, xuất hiện của mỗi boss, lần Rebirth đầu. Câu ngắn (≤ 80 ký tự), hợp giọng điệu `fantasy.tone`. Khóa dạng `ftue.<id bước OnboardingFlow>` (vd. `ftue.intro`, `ftue.first_upgrade`; bước 11 dùng đúng khoá này), `ch03_intro`, `boss_ch03_enter`.
7. Chạy `python3 $ROOT/scripts/validate.py --table characters chapters dialog` và `python3 $ROOT/scripts/originality_scan.py --path $D/steps/02_story`. Sửa tới khi không còn ERROR.
8. `python3 $ROOT/scripts/studio_state.py done world-story`.

## Ví dụ hướng đi (chỉ để hiểu mức chi tiết)

Mèo phi công Miso lái tàu trinh sát nhận tín hiệu SOS từ hành tinh nấm Lumora. Hạ cánh, dựng trạm phòng thủ bắn đàn sâu đá rơi từ quỹ đạo. Mỗi chương cứu một làng và một đồng đội mới. Rebirth là "phóng lại tàu lên quỹ đạo" mang theo lõi năng lượng.

## Đầu ra

`$D/steps/02_story/world.md`, `characters.csv`, `chapters.csv`, `dialog.csv`; `$D/glossary.yaml` đã điền.

## Cổng

Glossary không còn ô trống; mỗi chương có ít nhất một tính năng mở hoặc boss; originality_scan không ERROR.
