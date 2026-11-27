---
name: player-journey
description: Viết hành trình người chơi cho game Idle RPG từ kết quả simulator: FTUE tân thủ, kịch bản mở khoá tính năng và kịch bản tân thủ (chỉ tay, khoá màn hình, bắt buộc chọn, thưởng; kiểm bằng onboarding_check.py), dòng thời gian D0–D30, thời điểm nạp lần đầu, các mốc kẹt và cách gỡ (miễn phí, quảng cáo, trả phí), kịch bản VIP, quay lại. Dùng ở bước 11.
---

# 11 · player-journey: hành trình người chơi

`$ROOT` = hai cấp trên thư mục file này. `$D` = thư mục thiết kế hiện tại. `$REF` = bộ tham chiếu (`python3 $ROOT/scripts/ref.py path`; trống = không dùng; xem `rules.md` §1).

## Đọc trước

- `$ROOT/references/rules.md`.
- `$D/steps/10_sim/out/milestones.csv`, `stuck_points.csv`, `timeline_*.csv`, `$D/steps/10_sim/sim_report.md`.
- `$D/data/ContentsOpen.csv`, `IAPPacks.csv`, `VipTiers.csv`, `AdPlacement.csv`, `$D/steps/02_story/dialog.csv`, `$D/steps/01_vision/answers.yaml` (`monetization.pressure`, `fantasy.day1_quote`, `fantasy.anti_goals`).
- Bộ tham chiếu (nếu có): ghi chú `python3 $ROOT/scripts/ref.py note player-journey` và các file ghi chú đó chỉ tới.

## Các bước

1. **FTUE** (`steps/11_journey/FTUE.csv`): máy trạng thái hướng dẫn: mỗi bước có điều kiện bắt đầu, tay chỉ vào đâu, điều kiện xong, cách tiếp tục khi người chơi thoát giữa chừng. Khung mặc định 8 bước: nâng cấp → chế độ phụ đầu → mở vũ khí → rút → gộp → Rebirth → thêm đơn vị → xong; có bộ tham chiếu thì giữ khung và điều kiện của bộ, `_source` từng bước. Đổi tên theo glossary, gắn `dialog_key` và `analytics_event` (`ftue_step_<n>_start/done`). Bước mới → PROPOSED.
2. **Kịch bản mở khoá và tân thủ** (bắt buộc). Bắt đầu từ mẫu `$ROOT/templates/onboarding/` (đọc `README.md` ở đó để biết ngôn ngữ biểu thức).
   - `steps/11_journey/UnlockRules.csv`: mọi dòng `ContentsOpen.csv` phải có luật, cùng mốc. Luật theo vị trí dùng `reached(S, L)` (ví dụ `reached(1, 3)`, `reached(13)`), không viết `stage >= S AND level >= L` vì sai khi đã sang stage sau. Mỗi dòng có `ui_before` (UI trước khi mở), `story_reason` (lý do theo cốt truyện), khóa lời gợi ý và thông báo mở.
   - `steps/11_journey/OnboardingFlow.csv`: luồng bước dialog, point, block, choice, reward, unlock; khóa thoại `ftue.<id>`, event `onb_<id>_done`. `FTUE.csv` là bản tóm tắt tuyến tính cho dev và phải khớp luồng này.
   - `python3 $ROOT/scripts/onboarding_check.py --profile f2p_active --days 3`: sửa hai bảng tới khi không còn ERROR. Kết quả ở `onboarding_check.md` (có sơ đồ mermaid) và `onboarding_check.json`.
3. **Dòng thời gian** `steps/11_journey/journey.md`, theo hồ sơ `f2p_active` của simulator: phút 0–30 từng bước, giờ 1–2, ngày 1, 2, 3, 7, 14, 30. Mỗi mốc: người chơi thấy gì, mở gì, cảm xúc mong muốn, số liệu sim (phút chơi tích cực). Ngày 1 phải tạo ra được câu `fantasy.day1_quote`.
4. **Năm nhóm người chơi**: không trả tiền tích cực / vừa / thấp, người nạp nhỏ, người nạp vừa, VIP. Mỗi nhóm một đoạn: khác biệt so với f2p_active (lấy từ `milestones.csv`), rủi ro bỏ game.
5. **Nạp lần đầu**: chọn thời điểm (thường ngay sau điểm kẹt đầu tiên trong `stuck_points.csv` hoặc sau Rebirth đầu), gói (từ `IAPPacks.csv`), điều kiện trigger, lý do đúng lúc. Ghi vào `steps/11_journey/OfferTriggers.csv` (không sửa `data/IAPPacks.csv`: file đó thuộc bước 09).
6. **Mốc kẹt** (`steps/11_journey/StuckFixes.csv`): mỗi dòng của `stuck_points.csv` (gộp các dòng cùng nguyên nhân) → vị trí, hồ sơ, dấu hiệu đo được (event analytics), nguyên nhân (bảng/công thức), cách gỡ miễn phí (nguồn nào, chờ bao lâu), cách gỡ bằng quảng cáo (`AdPlacement`), cách gỡ trả phí (sku), offer kèm theo.
7. **VIP**: quyền lợi theo `VipTiers.csv`, nhịp offer (không quá 1 offer mới mỗi phiên), nội dung riêng, giới hạn để trả tiền không bỏ qua toàn bộ nội dung.
8. **Quay lại**: phần thưởng cho người bỏ 3, 7, 14 ngày; thông báo đẩy (để skill 12 dùng).
9. `python3 $ROOT/scripts/validate.py --table FTUE UnlockRules OnboardingFlow StuckFixes OfferTriggers`, `python3 $ROOT/scripts/export_xlsx.py --book Journey`, `python3 $ROOT/scripts/studio_state.py done player-journey`.

## Đầu ra

`$D/steps/11_journey/journey.md`, `FTUE.csv`, `UnlockRules.csv`, `OnboardingFlow.csv`, `onboarding_check.md`, `onboarding_check.json`, `StuckFixes.csv`, `OfferTriggers.csv`; `$D/output/excel/Journey.xlsx`.

## Cổng

Mọi điểm kẹt có đủ ba cách gỡ; `onboarding_check.py` không có ERROR; FTUE tới Rebirth đầu nằm trong mục tiêu 1–2 giờ của hồ sơ tích cực.
