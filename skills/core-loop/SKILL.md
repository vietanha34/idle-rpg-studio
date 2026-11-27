---
name: core-loop
description: Chốt đại lượng sức mạnh, vẽ vòng chơi phút/giờ/ngày, danh sách chế độ và lịch mở tính năng (ContentsOpen) cho game Idle RPG. Dùng ở bước 03 hoặc khi đổi lịch mở tính năng.
---

# 03 · core-loop: vòng chơi và lịch mở tính năng

`$ROOT` = hai cấp trên thư mục file này. `$D` = thư mục thiết kế hiện tại. `$REF` = bộ tham chiếu (`python3 $ROOT/scripts/ref.py path`; trống = không dùng; xem `rules.md` §1).

## Đọc trước

- `$ROOT/references/rules.md`, `$ROOT/references/handbook.md` (sáu khối, mục tiêu nhịp).
- `$D/steps/01_vision/answers.yaml`, `brief.md`, `$D/steps/02_story/chapters.csv`, `$D/glossary.yaml`.
- Bộ tham chiếu (nếu có): ghi chú `python3 $ROOT/scripts/ref.py note core-loop` và các file ghi chú đó chỉ tới.

## Các bước

1. **Đại lượng sức mạnh**: một đại lượng duy nhất (ví dụ DPS). Viết công thức gộp ở mức khái niệm: nguồn nào nhân, nguồn nào cộng (theo chuỗi của bộ tham chiếu nếu có). Chi tiết số để skill 06.
2. **Ba vòng chơi**: vòng phút (bắn, nhặt tiền, nâng cấp), vòng giờ (rút/gộp, boss, Rebirth), vòng ngày (điểm danh, nhiệm vụ, offline, sự kiện). Mỗi vòng: hành động, phần thưởng, tiền tệ chạy qua, thời lượng mục tiêu. Vẽ bằng một sơ đồ mermaid trong `core_loop.md`.
3. **Chế độ chơi**: chế độ chính + các chế độ phụ trong `gameplay.side_modes_phase1`; mỗi chế độ ghi mục đích (nguồn tiền nào) và chế độ tương ứng trong bộ tham chiếu nếu có.
4. **Lịch mở tính năng** (`data/ContentsOpen.csv`, schema `ContentsOpen`): có bộ tham chiếu thì giữ đúng các mốc (stage, level) của bộ cho tính năng có tương ứng, `_source` trỏ dòng của bảng `tables.contents_open`; tính năng mới hoặc không có bộ → PROPOSED theo "Mục tiêu nhịp". Cột `chapter` khớp `chapters.csv`; `reason` = lý do trong truyện.
5. **Luật mở**: cách đánh số vị trí (mặc định n = 10·stage + level, cả hai từ 0), luật mở đặc biệt (ví dụ Rebirth mở sau lần thua đầu). Có bộ tham chiếu thì chép nguyên luật và nguồn.
6. Kiểm nhịp: đối chiếu lịch mở với "Mục tiêu nhịp" (handbook). Ghi dự đoán thời gian tới từng mốc (sẽ được skill 10 kiểm).
7. `python3 $ROOT/scripts/validate.py --table ContentsOpen`, rồi `python3 $ROOT/scripts/studio_state.py done core-loop`.

## Đầu ra

- `$D/steps/03_loop/core_loop.md`: đại lượng sức mạnh, 3 vòng + sơ đồ, chế độ, luật mở, bảng dự đoán nhịp.
- `$D/data/ContentsOpen.csv`.

## Cổng

Mỗi tính năng mở có stage, lý do, chương, nguồn; tính năng thứ 5 mở trong ngày 1 theo dự đoán.
