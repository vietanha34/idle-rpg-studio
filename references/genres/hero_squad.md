# Kiểu game: đội anh hùng

Người chơi sưu tầm anh hùng, xếp đội tối đa 5 người và để đội tự đánh qua các stage. Sức mạnh đến từ cấp (vàng + kinh nghiệm), sao (gộp bản trùng từ triệu hồi) và độ hiếm. Thu nhập khi vắng mặt là rương AFK. Mặc định không có Rebirth: tường stage được vượt bằng triệu hồi, lên sao và thời gian. Đọc SKILL.md theo bảng `terms` của kiểu này trong `references/genres.yaml`. Ghi chú dưới đây chỉ nêu chỗ khác kiểu bắn phòng thủ.

## interview
- Bỏ các câu trong `skip_questions`. Hỏi các câu con của `gameplay.genre` (vai trò và phe, cách anh hùng mạnh lên).
- Câu về Rebirth: mặc định "không có"; nếu người dùng muốn một lớp reset (vd. "thăng hoa" đội), ghi D-entry và thêm vào model.

## world-story
- Mỗi chương là một vùng đất với 10 stage và một boss cuối. Mỗi anh hùng cần một dòng tiểu sử, phe và vai trò; nhân vật chính của truyện thường là anh hùng có sẵn.

## core-loop
- Đại lượng sức mạnh: sức mạnh đội. Vòng phút: đánh stage, lên cấp. Vòng giờ: triệu hồi, lên sao, boss chương. Vòng ngày: rương AFK, điểm danh, nhiệm vụ.
- Lịch mở tính năng theo stage (n = stage, từ 0): triệu hồi, đội 3 → 5 người, tháp/thử thách, đấu trường.

## hero-system
- Đây là trục chính. Bảng `HeroAxis` cho độ hiếm × vai trò × phe; mỗi anh hùng có chỉ số gốc, hệ số theo cấp, theo sao.
- Trần cấp theo sao (`level.cap_base + cap_per_star × sao`) là cổng chính giữ người chơi triệu hồi.

## arsenal
- Không có vũ khí riêng thì bảng `Weapon` để trống hoặc dùng cho trang bị (khi `gameplay.hero_growth` có trang bị): `atk_damage` = sức mạnh cộng thêm, `atk_speed` bỏ qua (để 1).
- Gacha = triệu hồi anh hùng: tỉ lệ theo độ hiếm, bảo hiểm (pity), số anh hùng mỗi độ hiếm trong pool (`Gacha.csv`).

## formulas
- Công thức chính: sức mạnh đội địch theo stage (boss ×boss_mult mỗi chương), thưởng stage (vàng, kinh nghiệm), giá lên cấp, trần cấp theo sao, sức mạnh anh hùng (độ hiếm × cấp × sao), số bản trùng cho mỗi sao, tỉ lệ triệu hồi, rương AFK.
- `rules_ref.py` của game theo giao kèo của `scripts/squad_model.py` (docstring): stage_power, stage_reward, level_cost, level_cap, hero_power, star_cost, summon_rarity. Không viết thì skill 10 điền tham số vào khối `squad` của sim_config.

## progression
- `StageInfo` = một dòng mỗi stage (sức mạnh địch, thưởng, có boss); `WaveInfo` không dùng.
- Thua không lùi stage: người chơi đánh lại stage trước để farm (`farm_share` thưởng) rồi thử lại.

## economy
- Tiền mềm: vàng và kinh nghiệm (hai nguồn cùng chặn lên cấp). Tiền cứng: ngọc (qua stage lần đầu, boss ×3, điểm danh, AFK). Chỗ tiêu chính của ngọc: triệu hồi.
- Rương AFK là nguồn lớn nhất khi vắng mặt; trần giờ (mặc định 12 h) quyết định tần suất mở game.

## simulator
- Dùng `scripts/squad_model.py` và `templates/sim/sim_config_squad.yaml` (số mặc định đã chỉnh để qua cổng mốc của file đó).
- Mua tham lam = lên cấp anh hùng có (Δ sức mạnh / vàng) lớn nhất; ngọc dùng hết cho triệu hồi; bản trùng tự lên sao.
- Điểm kẹt chính: trần cấp (đủ vàng nhưng không lên được) và tường boss chương. Đo thêm: tỉ trọng sức mạnh từ cấp so với sao và độ hiếm sau ngày 3.
