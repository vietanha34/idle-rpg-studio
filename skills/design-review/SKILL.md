---
name: design-review
description: Rà chéo toàn bộ thiết kế game Idle RPG trước khi đóng gói: validator bảng, số so với bộ tham chiếu, số lệch giữa các file, tính nguyên bản, PROPOSED còn chờ, kèm một lượt rà độc lập. Dùng ở bước 15 hoặc khi muốn kiểm tra sức khoẻ thiết kế.
---

# 15 · design-review: rà chéo

`$ROOT` = hai cấp trên thư mục file này. `$D` = thư mục thiết kế hiện tại. `$REF` = bộ tham chiếu (`python3 $ROOT/scripts/ref.py path`; trống = không dùng; xem `rules.md` §1).

## Đọc trước

`$ROOT/references/rules.md`, `$D/decisions.md`, `$D/.studio/state.json` (qua `studio_state.py status`).
- Bộ tham chiếu (nếu có): ghi chú `python3 $ROOT/scripts/ref.py note design-review` và các file ghi chú đó chỉ tới.

## Chia việc

Chế độ chạy `max` (`studio_state.py mode`) và được phép dùng subagent: giao bốn nhóm dưới cho bốn agent cùng lúc (mục 1, mục 2, mục 3, và nhóm "số so với bộ tham chiếu" tách từ mục 1). Mỗi agent chỉ đọc, trả về danh sách mục theo ba mức; bạn gộp và viết `steps/15_review/review.md`. Chế độ khác: tự làm lần lượt.

## Các bước

1. **Máy kiểm**:
   - `python3 $ROOT/scripts/studio_state.py status`: mọi bước 01–14 phải `done`, không `stale`.
   - `python3 $ROOT/scripts/validate.py --strict`.
   - `python3 $ROOT/scripts/originality_scan.py`.
   - `python3 $D/steps/06_formulas/rules_ref.py` (PASS hết).
   - `python3 $ROOT/scripts/onboarding_check.py --design $D`: ERROR là mục **Chặn**, WARN là mục **Nên sửa**.
   - Có bộ tham chiếu: với mỗi dòng CSV có `_source` trỏ tới bảng của bộ (thư mục trong `data_dirs` của `ref.yaml`), viết một script ngắn so giá trị với bảng gốc; in dòng lệch.
   - Chạy lại simulator (lệnh ở skill 10) nếu `steps/10_sim/out` cũ hơn bất kỳ CSV nào.
2. **Nhất quán chéo**: số vũ khí trong `arsenal.md` = số dòng `Weapon.csv`; tính năng trong `chapters.csv` = `ContentsOpen.csv`; sku trong `OfferTriggers.csv`, `StuckFixes.csv`, `LiveOpsCalendar.csv` có trong `IAPPacks.csv`; event trong `FTUE.csv` và `analytics_event` trong `OnboardingFlow.csv` có trong `events.csv`; `art_key` có trong `AssetList.csv` (kể cả boss trong `BossInfo.csv` và sự kiện trong `EventInfo.csv`, vì bước 14 có thể đã chạy trước 07 và 12); nhiệm vụ và sự kiện của bước 12 có event trong `events.csv` (bước 13 có thể chạy song song với 12); tên trong mọi file khớp `glossary.yaml`. Thiếu thì ghi mục **Nên sửa** và chạy lại 13 hoặc 14.
3. **Lượt rà độc lập**: nếu được phép dùng subagent, giao cho một agent mới chỉ thư mục `$D` và file `rules.md` (không đưa kết luận của bạn), yêu cầu tìm lỗi logic thiết kế, lỗ hổng kinh tế, chỗ người chơi kẹt không lối ra, chỗ vi phạm quy tắc. Không có subagent thì tự đọc lại `brief.md`, `journey.md`, `sim_report.md` với con mắt người phản biện.
4. **Báo cáo** `steps/15_review/review.md`: ba mức: **Chặn** (phải sửa trước khi đóng gói), **Nên sửa**, **Ghi chú**. Mỗi mục: file:dòng, vấn đề, bước cần chạy lại. Cuối báo cáo: danh sách PROPOSED còn chờ duyệt.
5. `python3 $ROOT/scripts/studio_state.py done design-review`.

## Đầu ra

`$D/steps/15_review/review.md`.

## Cổng

Không còn mục **Chặn**. Còn thì báo người dùng và để skill 00 chạy lại bước tương ứng.
