---
name: economy
description: Thiết kế kinh tế game Idle RPG: ba loại tiền, nguồn và chỗ tiêu theo ngày cho người chơi không trả tiền, quảng cáo thưởng, offline, chống lạm phát. Dùng ở bước 08 hoặc khi đổi nguồn/chỗ tiêu tiền.
---

# 08 · economy: tiền tệ, nguồn, chỗ tiêu, quảng cáo

`$ROOT` = hai cấp trên thư mục file này. `$D` = thư mục thiết kế hiện tại. `$REF` = bộ tham chiếu (`python3 $ROOT/scripts/ref.py path`; trống = không dùng; xem `rules.md` §1).

## Đọc trước

- `$ROOT/references/rules.md`, `$ROOT/references/handbook.md` (ngưỡng "Tiền cứng miễn phí/ngày").
- `$D/steps/01_vision/answers.yaml` (vòng kiếm tiền, `gameplay.offline*`), `$D/steps/06_formulas/*`, `$D/data/StageInfo.csv`, `Gacha.csv`, `RebirthUpgradeInfo.csv`, `ContentsOpen.csv`, `$D/glossary.yaml`.
- Bộ tham chiếu (nếu có): ghi chú `python3 $ROOT/scripts/ref.py note economy` và các file ghi chú đó chỉ tới.

## Các bước

1. **Tiền tệ** (`data/Currency.csv`): 3 loại mặc định (mềm, cứng, Rebirth) theo `monetization.currencies`, thêm tiền sự kiện chỉ khi skill 12 cần. Cột `ref_equiv` = tiền tương ứng trong bộ tham chiếu.
2. **Nguồn** (`data/Sources.csv`): mọi nguồn của mỗi loại tiền, lượng mỗi ngày cho người chơi không trả tiền tích cực, mốc mở (điểm danh 7 ngày, hạ boss, chế độ phụ, heo đất...). Nguồn có trong bộ tham chiếu chép số và nguồn.
3. **Chỗ tiêu** (`data/Sinks.csv`): giá rút, nâng cấp, nâng cấp Rebirth, reroll...; tham chiếu bảng/công thức.
4. **Quảng cáo** (`data/AdPlacement.csv`): mỗi chỗ trong `monetization.ad_placements` một dòng: chỗ đặt, phần thưởng, giới hạn ngày, cooldown, mốc mở. Interstitial theo `monetization.interstitial_start`. Mọi dòng ghi đi qua `RewardRouter.Grant`, tắt bằng cờ.
5. **Cân bằng tiền cứng**: bảng ngày 1–30 trong `steps/08_economy/economy.md`: tổng tiền cứng miễn phí/ngày, số lượt rút tương đương. Ngưỡng: ≥ 1 lượt rút/ngày (handbook). Không đạt → đề xuất nguồn PROPOSED, không đổi số có nguồn.
6. **Offline**: luật offline (trần giờ, hệ số, nhân thưởng theo `gameplay.offline_bonus`), ghi nguồn.
7. **Rủi ro lạm phát**: liệt kê nguồn không có chỗ tiêu, tiền nào dồn ứ sau ngày 7.
8. `python3 $ROOT/scripts/validate.py --table Currency Sources Sinks AdPlacement`, `python3 $ROOT/scripts/export_xlsx.py --book Economy`, `python3 $ROOT/scripts/studio_state.py done economy`.

## Đầu ra

`$D/data/{Currency,Sources,Sinks,AdPlacement}.csv`, `$D/steps/08_economy/economy.md`, `$D/output/excel/Economy.xlsx`.

## Cổng

Mọi nguồn có chỗ tiêu; tiền cứng miễn phí ≥ 1 lượt rút/ngày; mọi đường quảng cáo qua RewardRouter.
