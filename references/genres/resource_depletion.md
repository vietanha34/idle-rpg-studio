# Kiểu game: cạn tài nguyên

Người chơi khai thác hết tài nguyên một khu (cây trên hành tinh, quặng trong tầng mỏ) rồi chuyển sang khu mới khó hơn và giá trị hơn. Không có thua: nút nào rồi cũng hết, câu hỏi là mất bao lâu. Đọc SKILL.md theo bảng `terms` của kiểu này trong `references/genres.yaml`. Ghi chú dưới đây chỉ nêu chỗ khác kiểu bắn phòng thủ.

## interview
- Bỏ các câu trong `skip_questions`. Hỏi các câu con của `gameplay.genre` (tài nguyên, đơn vị khu, chuỗi chế biến, cách chuyển khu).

## world-story
- Mỗi chương là một hoặc vài khu khai thác (hành tinh, khu rừng). Lý do trong truyện cho việc khai thác hết rồi rời đi (hồi sinh hành tinh, trồng lại, đưa gỗ về...).
- "Kẻ thù" có thể không có; xung đột đến từ môi trường, đối thủ cạnh tranh hoặc thời hạn.

## core-loop
- Đại lượng sức mạnh: sức khai thác mỗi giây (có chuỗi chế biến thì là khâu chậm nhất: khai thác, chế biến, bán).
- Vòng phút: khai thác, nhặt tài nguyên, nâng cấp. Vòng giờ: hết khu → khu mới, dụng cụ mới, Rebirth. Vòng ngày như kiểu cũ.
- Lịch mở tính năng theo khu (n = 10·khu + tiến độ trong khu, cả hai từ 0).

## hero-system
- Trục điển hình: thợ/máy (số lượng × cấp), dụng cụ (bậc), quản lý hoặc pet (buff), Rebirth.

## arsenal
- "Vũ khí" = dụng cụ. Thay loại đạn bằng kiểu khai thác: một nút (chặt đơn), lan sang nút bên (cưa), phá vùng (nổ), xuyên nhiều lớp (khoan). Hiệu ứng tương tự: bổ sung độ bền giảm theo thời gian (mục), rơi thêm (may mắn).
- Schema `Weapon` giữ nguyên tên cột: `atk_damage` = sát thương lên độ bền mỗi lần, `atk_speed` = giây giữa hai lần.

## formulas
- Công thức chính: độ bền nút(khu, i), giá trị tài nguyên mỗi đơn vị độ bền theo khu, giá và giá trị 3 nâng cấp, giá thợ, sức chế biến và giá bán (nếu có chuỗi), phần thưởng Rebirth, offline.
- `rules_ref.py` của game theo giao kèo của `scripts/depletion_model.py` (docstring) nếu muốn model gọi công thức của game; không thì skill 10 điền tham số vào khối `depletion` của sim_config.

## progression
- `WaveInfo` = cụm tài nguyên trong khu (`enemy_count` = số nút, `enemy_hp_mul` = độ bền %, `enemy_money_mul` = giá trị %); `wave_duration` không dùng (không có thua) — để 100.
- Chuyển khu: tự động khi hết nút, hoặc người chơi bấm "rời đi" (theo `gameplay.zone_switch`).
- Rebirth thường mở sau khu 2–3; phần thưởng theo khu xa nhất.

## economy
- Tiền mềm = tài nguyên (hoặc tiền bán tài nguyên nếu có chuỗi chế biến). Thêm chỗ tiêu: nâng cấp từng khâu chuỗi.
- Offline thường chỉ ra tiền, không tiến khu (ghi rõ trong economy.md).

## simulator
- Dùng `scripts/depletion_model.py` và `templates/sim/sim_config_depletion.yaml`.
- Không có "thua": điểm kẹt là `stall` (vị trí đứng yên quá `stall_minutes`) và `buy_gap`. Ngưỡng hụt tường đo bằng thời gian khai thác một khu so với khu trước (×1,5–×3).

## player-journey
- FTUE mặc định: khai thác nút đầu → nâng cấp → thuê thợ → hết khu đầu, chuyển khu → rút dụng cụ → gộp → Rebirth → xong.

## art-audio-brief
- Mỗi khu một bộ nền và loại nút tài nguyên; hiệu ứng nút vỡ/đổ theo bậc dụng cụ; âm thanh khai thác theo loại dụng cụ.
