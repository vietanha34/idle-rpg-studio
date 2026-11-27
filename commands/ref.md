---
description: Kiểm tra bộ tham chiếu (ref pack) trước khi dùng: bản kê, đường dẫn, giao kèo rules_ref với simulator, cột bảng, chạy thử sim 1 ngày.
---

Chạy `python3 <plugin>/scripts/ref.py check $ARGUMENTS --sim` ở gốc repo game (không có đường dẫn thì kiểm bộ đang dùng trong `design/.ref` hoặc `IDLE_REF`; thêm `--genre <id>` nếu thiết kế chưa có `answers.yaml`).

Tóm tắt cho người dùng bằng vài dòng: bộ dùng được hay không, từng lỗi `ERR` kèm cách sửa (file nào, khoá nào trong `ref.yaml`), các cảnh báo `WARN` đáng chú ý, và các dòng `->` (bộ dùng cho bước nào). Không sửa file trong bộ nếu người dùng chưa yêu cầu.

Bộ chưa đạt chuẩn: dẫn người dùng tới `<plugin>/references/ref_pack_spec.md` (chuẩn bộ, khung trống ở `<plugin>/templates/ref_pack/`). Chưa có bộ nào: đề nghị `/idle:studio ref rea <tên game tương tự>` để REA xuất một bộ theo chuẩn đó.
