---
name: analytics
description: Định nghĩa KPI, danh sách event analytics, funnel, khóa remote config và kế hoạch A/B cho game Idle RPG. Dùng ở bước 13.
---

# 13 · analytics: KPI, event, remote config, A/B

`$ROOT` = hai cấp trên thư mục file này. `$D` = thư mục thiết kế hiện tại. `$REF` = bộ tham chiếu (`python3 $ROOT/scripts/ref.py path`; trống = không dùng; xem `rules.md` §1).

## Đọc trước

- `$ROOT/references/rules.md`, `$ROOT/references/handbook.md` (quy trình đổi bảng, tool sản xuất).
- `$D/steps/11_journey/*`, `$D/data/*.csv`, `$D/steps/10_sim/out/milestones.csv`, `$D/steps/01_vision/answers.yaml` (`production.analytics_sdk`).
- Bộ tham chiếu (nếu có): ghi chú `python3 $ROOT/scripts/ref.py note analytics` và các file ghi chú đó chỉ tới.

## Các bước

1. **KPI** (`steps/13_analytics/kpi.md`): retention D1/D7/D30, thời gian phiên, phiên/ngày, tỉ lệ hoàn thành FTUE, tỉ lệ nạp, ARPDAU, ARPPU, lượt xem quảng cáo thưởng/DAU, thời gian tới mốc thật / simulator. Mỗi KPI: định nghĩa, mục tiêu soft launch, ngưỡng báo động. Số mục tiêu là **mức tham chiếu ngành cần xác nhận**: ghi rõ như vậy, không bịa nguồn.
2. **Event** (`steps/13_analytics/events.csv`): mỗi bước FTUE (từ `FTUE.csv`), mỗi `analytics_event` của `OnboardingFlow.csv` (giữ đúng tên), mỗi điểm kẹt (`StuckFixes.csv` `symptom_metric`), mỗi mốc simulator (`milestones.csv`), mỗi giao dịch tiền (nguồn/chỗ tiêu), mỗi quảng cáo, mỗi IAP, Rebirth, phiên. Tên snake_case, tham số, KPI phục vụ.
3. **Funnel**: FTUE từng bước (theo thứ tự `OnboardingFlow.csv`, tách từng nhánh lựa chọn); nạp lần đầu (thấy offer → mở → mua).
4. **Remote config** (`steps/13_analytics/remote_config.csv`): một khóa cho mỗi bảng trong `data/` và mỗi hằng `Define` có khả năng chỉnh (ghi đè cả bảng từ xa), giá trị mặc định = bản đóng gói, test A/B gắn kèm.
5. **A/B** (`steps/13_analytics/ab_tests.md`): 3–5 test đầu (ví dụ hai biến thể bảng wave, giá gói nạp đầu, thời điểm interstitial). Mỗi test: giả thuyết, biến thể, KPI chính, cỡ mẫu tối thiểu, thời gian chạy.
6. **Dashboard**: mô tả dashboard "thời gian tới mốc thật vs simulator", nguồn event.
7. `python3 $ROOT/scripts/validate.py --table events remote_config`, `python3 $ROOT/scripts/export_xlsx.py --book Analytics`, `python3 $ROOT/scripts/studio_state.py done analytics`.

## Đầu ra

`$D/steps/13_analytics/kpi.md`, `events.csv`, `remote_config.csv`, `ab_tests.md`, `$D/output/excel/Analytics.xlsx`.

## Cổng

Mọi bước FTUE, mọi bước `OnboardingFlow.csv` và mọi điểm kẹt có event đo được; mọi bảng số có khóa remote config.
