---
description: Sinh trang playground HTML một file để chơi thử bản thiết kế hiện tại (màn đánh, HUD, nâng cấp, rút/gộp, Rebirth, offline, chỉnh số trực tiếp, chạy kịch bản tân thủ).
---

Chạy `python3 <plugin>/scripts/playground.py` ở gốc repo game (đọc docstring để biết lược đồ dữ liệu). Tham số người dùng gõ thêm: $ARGUMENTS

- Không tham số: dùng thiết kế hiện tại (`design/.current`): `$D/steps/10_sim/sim_config.yaml` + `model.py` nếu có, không thì mẫu sim_config và model của kiểu game cùng bộ tham chiếu / bộ khởi đầu. Ghi `$D/steps/10_sim/playground.html`.
- Người dùng nêu kiểu game, hoặc chưa có thiết kế: thêm `--genre <defense_shooter|resource_depletion|hero_squad>` (chế độ mẫu, ghi `./playground.html`).
- Kịch bản tân thủ: mặc định (`--flow auto`) nhúng `$D/steps/11_journey/OnboardingFlow.csv` + `UnlockRules.csv` (lời thoại từ `steps/02_story/dialog.csv`) nếu có; `--flow template` dùng mẫu `templates/onboarding/`; `--flow none` tắt. Trang khoá tính năng, chỉ tay, chặn, hỏi lựa chọn đúng như kịch bản.
- Có thể truyền thêm `--design D`, `--config`, `--model`, `--ref`, `--positions N`, `-o file.html`.

Nếu script báo lỗi (thiếu rules_ref, số tràn ngay vị trí đầu...), báo nguyên văn cho người dùng và gợi ý bước cần chạy (skill `formulas` hoặc `simulator`); không tự sửa model.

Có công cụ đăng Artifact thì đăng file HTML vừa sinh (riêng tư) và đưa link; không thì đưa đường dẫn file để mở bằng trình duyệt. Sau đó tóm tắt trong 3 dòng:
1. Màn đánh mô phỏng theo bảng tính sẵn bằng công thức thật của thiết kế; chạy/dừng, tốc độ ×1 tới ×1000, tới stage bất kỳ, xem DPS so với yêu cầu.
2. Tự mua hoặc mua tay nâng cấp, rút/gộp, Rebirth, vắng mặt 8 giờ; biểu đồ tiến trình, tường, khoảng mua và cảnh báo theo ngưỡng handbook.
3. Thanh trượt chỉnh hệ số (HP, thưởng, giá, boss, tỉ lệ rút, offline); "Xuất số đã chỉnh" cho danh sách hệ số nhân để áp tay vào sim_config / rules_ref, rồi chạy lại simulator (skill `simulator`) để kiểm.
4. Có kịch bản tân thủ thì thẻ "Kịch bản tân thủ" chạy nó trên trang: tính năng khoá/mở theo UnlockRules, tay chỉ, bước chặn, hộp chọn A/B; nút "Thoát giữa chừng" thử cột resume.
