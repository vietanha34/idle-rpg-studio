---
name: gdd-compile
description: Ghép toàn bộ thiết kế game Idle RPG thành GDD đầy đủ 14 tab dạng Markdown (và Claude Doc nếu có connector), kèm file Excel tổng GameData.xlsx. Dùng ở bước 16 hoặc khi cần xuất lại GDD sau khi sửa.
---

# 16 · gdd-compile: xuất GDD

`$ROOT` = hai cấp trên thư mục file này. `$D` = thư mục thiết kế hiện tại.

## Đọc trước

`$ROOT/references/rules.md`, `$ROOT/references/gdd_outline.md` (khung 14 tab và nguồn từng tab), `$D/steps/15_review/review.md` (không còn mục Chặn), mọi file trong `$D`.

## Các bước

1. Kiểm `steps/15_review/review.md` không còn mục **Chặn**; còn thì dừng và báo.
2. Chạy `python3 $ROOT/scripts/export_xlsx.py --all-in-one` để có `output/excel/GameData.xlsx` và từng workbook.
3. Viết từng tab theo `gdd_outline.md` vào `$D/output/gdd/NN_<tên>.md`.
   - Chế độ chạy `max` và được phép dùng subagent: giao mỗi tab 01–13 cho một agent (tối đa 5 agent một đợt). Mỗi agent nhận: tên file tab, dòng nguồn của tab trong `gdd_outline.md`, quy tắc viết dưới đây, `rules.md`, `glossary.yaml`; chỉ ghi đúng file tab của mình. Bạn viết tab 00 sau cùng (cần tóm tắt các tab khác), rồi đọc lướt cả bộ để sửa chỗ lệch giọng hoặc lệch số.
   - Chế độ khác: tự viết lần lượt.
   Quy tắc viết:
   - Câu đầu mỗi tab là kết luận (con số, quyết định), không mở bằng "Tài liệu này…".
   - Bảng nhỏ (≤ 15 dòng) đưa thẳng vào; bảng lớn tóm tắt + trỏ tới sheet trong `GameData.xlsx`.
   - Công thức dạng khối LaTeX, kèm nguồn (bộ tham chiếu hoặc PROPOSED) và nhãn tin cậy.
   - Sơ đồ (vòng chơi, điều hướng màn hình, FTUE) dạng mermaid.
   - Tab Hành trình có mục "Kịch bản mở khoá và tân thủ": bảng `UnlockRules.csv`, các bước `OnboardingFlow.csv` và sơ đồ mermaid lấy từ `steps/11_journey/onboarding_check.md`.
   - Tên theo glossary; không tên gốc (chạy `originality_scan.py --path $D/gdd`).
4. `output/gdd/00_overview.md` có bảng "Trạng thái thiết kế": mỗi bước, ngày xong, đã duyệt, PROPOSED còn chờ.
5. **Xuất Claude Doc** (nếu phiên có connector Claude Docs và người dùng muốn): tạo một doc tên "<Tên game> · GDD", mỗi file `output/gdd/NN_*.md` một tab theo đúng thứ tự, đặt tab "00 Tổng quan" đầu tiên. Không có connector thì chỉ để Markdown và nói rõ.
6. `python3 $ROOT/scripts/studio_state.py done gdd-compile`. Báo người dùng: đường dẫn `output/gdd/`, link doc (nếu có), `GameData.xlsx`.

## Đầu ra

`$D/output/gdd/00_overview.md` … `13_data_appendix.md`, `$D/output/excel/GameData.xlsx` + các workbook, (tuỳ chọn) Claude Doc.

## Cổng

Đủ 14 tab; originality_scan trên `output/gdd/` không ERROR.
