---
name: liveops
description: Lập kế hoạch LiveOps 12 tuần cho game Idle RPG: nhiệm vụ ngày/tuần/mùa, battle pass, sự kiện, giữ chân, thông báo, kiểm lại kinh tế bằng simulator. Dùng ở bước 12.
---

# 12 · liveops: sự kiện và giữ chân

`$ROOT` = hai cấp trên thư mục file này. `$D` = thư mục thiết kế hiện tại. `$REF` = bộ tham chiếu (`python3 $ROOT/scripts/ref.py path`; trống = không dùng; xem `rules.md` §1).

## Đọc trước

- `$ROOT/references/rules.md`.
- `$D/steps/08_economy/economy.md`, `$D/data/Pass.csv`, `IAPPacks.csv`, `$D/steps/11_journey/journey.md`, `$D/steps/02_story/chapters.csv`.
- Bộ tham chiếu (nếu có): ghi chú `python3 $ROOT/scripts/ref.py note liveops` và các file ghi chú đó chỉ tới.

## Các bước

1. **Nhiệm vụ** (`data/MissionInfo.csv`): ngày, tuần, mùa, thành tựu; mục tiêu theo hành động của game. Có bộ tham chiếu thì chép cấu trúc và số nhiệm vụ của bộ.
2. **Mùa pass**: độ dài mùa, XP/level từ `Pass.csv`.
3. **Sự kiện** (`data/EventInfo.csv` + `steps/12_liveops/LiveOpsCalendar.csv`): 12 tuần đầu sau ra mắt. Mỗi sự kiện: tuần, loại (sự kiện một lần, tháp, xếp hạng, nhân đôi phần thưởng, thử thách boss...), thời lượng, phần thưởng, tiền cứng thêm vào kinh tế, offer kèm (sku). Chủ đề gắn với chương/nhân vật.
4. **Giữ chân**: điểm danh 7 ngày, chuỗi ngày, trần offline, thông báo đẩy (khi đầy offline, khi sự kiện mở, khi pass sắp hết), phần thưởng quay lại (từ skill 11).
5. **Kiểm kinh tế**: thêm tiền cứng của sự kiện vào `steps/10_sim/profiles.yaml` (khóa `hard_per_day` theo tuần trung bình) rồi chạy lại simulator (lệnh ở skill 10). Không mốc nào được lệch thêm quá ±20%; lệch thì giảm phần thưởng sự kiện (số PROPOSED), không đổi số có nguồn.
6. `steps/12_liveops/liveops.md`: lịch 12 tuần dạng bảng, nguyên tắc chọn sự kiện, quy trình vận hành một sự kiện (chuẩn bị, remote config, theo dõi KPI).
7. `python3 $ROOT/scripts/validate.py --table MissionInfo LiveOpsCalendar`, `python3 $ROOT/scripts/export_xlsx.py --book LiveOps`, `python3 $ROOT/scripts/studio_state.py done liveops`.

## Đầu ra

`$D/steps/12_liveops/LiveOpsCalendar.csv`, `steps/12_liveops/liveops.md`, `$D/data/MissionInfo.csv`, `EventInfo.csv`, `$D/output/excel/LiveOps.xlsx`.

## Cổng

Simulator chạy lại có sự kiện vẫn qua cổng; mỗi tuần có ít nhất một hoạt động.
