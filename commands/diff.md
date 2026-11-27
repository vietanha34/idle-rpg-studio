---
description: So sánh kết quả simulator trước/sau một thay đổi thiết kế (mốc, cổng, điểm kẹt) và liệt kê các bước pipeline cần chạy lại.
---

Dùng `python3 <plugin>/scripts/sim_diff.py` (đọc docstring) cho thư mục thiết kế hiện tại. Chọn lệnh theo tham số người dùng gõ thêm: $ARGUMENTS

- Không có tham số, hoặc `run`: `sim_diff.py run` (chụp `steps/10_sim/out` hiện tại làm bản "trước", chạy lại sim với đúng tham số của skill `simulator`, so sánh, ghi `steps/10_sim/diff.md`, in bước lỗi thời). Người dùng ghi số ngày thì thêm `--days N`.
- `snapshot [tên]`: `sim_diff.py snapshot --name <tên>` (chụp trước khi sửa thiết kế, để so sau).
- `compare [A] [B]`: `sim_diff.py compare A B` (A/B là tên ảnh chụp hoặc thư mục out; bỏ trống thì A = ảnh chụp mới nhất, B = out hiện tại). Thêm `--all` nếu người dùng muốn xem mọi mốc.

Nếu `steps/10_sim/model.py`, `profiles.yaml` hoặc `sim_config.yaml` chưa có (bước 10 chưa chạy), báo người dùng chạy skill `simulator` trước, không tự tạo.

Sau khi chạy, tóm tắt cho người dùng trong vài dòng, không dán lại cả bảng:
1. Mốc lệch quá 10% (hồ sơ, mốc, trước → sau, %), nhóm theo hồ sơ nếu nhiều.
2. Cổng: đạt/trượt trước → sau, kèm mốc lệch mục tiêu hoặc chưa đạt mới xuất hiện.
3. Điểm kẹt: tổng trước → sau, hồ sơ tăng nhiều nhất.
4. File đầu vào đã đổi (nếu có) và các bước cần chạy lại theo mục "Bước cần chạy lại" (thường là 10 simulator để ghi `done`/duyệt lại, rồi 11, 13 và các bước sau). Hỏi người dùng có chạy lại các bước đó không; không tự gọi `studio_state.py done`.

Ghi đường dẫn `steps/10_sim/diff.md` để người dùng mở bảng đầy đủ.
