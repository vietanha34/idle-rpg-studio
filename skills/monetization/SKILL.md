---
name: monetization
description: Thiết kế gói IAP, shop, battle pass, cấp VIP, thang giá theo bậc store và trigger offer cho game Idle RPG. Dùng ở bước 09 hoặc khi thêm/sửa gói, giá, pass, VIP.
---

# 09 · monetization: IAP, shop, pass, VIP

`$ROOT` = hai cấp trên thư mục file này. `$D` = thư mục thiết kế hiện tại. `$REF` = bộ tham chiếu (`python3 $ROOT/scripts/ref.py path`; trống = không dùng; xem `rules.md` §1).

## Đọc trước

- `$ROOT/references/rules.md`.
- `$D/steps/01_vision/answers.yaml` (vòng kiếm tiền, `production.markets`), `$D/steps/08_economy/economy.md`, `$D/data/Currency.csv`, `Gacha.csv`, `Sources.csv`, `$D/glossary.yaml`.
- Bộ tham chiếu (nếu có): ghi chú `python3 $ROOT/scripts/ref.py note monetization` và các file ghi chú đó chỉ tới.

## Các bước

1. **Thang giá**: các bậc giá USD chuẩn của store ($0,99, $1,99, $4,99, $9,99, $19,99, $49,99, $99,99; có bộ tham chiếu thì dùng đúng thang của bộ). Tiền cứng mỗi đô ở gói cơ sở = mốc so sánh.
2. **Gói** (`data/IAPPacks.csv`): mỗi gói: sku (`<game>.<loại>.<giá>`), nội dung, giá trị quy đô (`value_usd_equiv`), `value_per_usd` so với gói cơ sở, trigger, giới hạn mua, phân khúc. Bắt buộc có: gói nạp lần đầu (`monetization.first_purchase`), bỏ quảng cáo nếu `monetization.remove_ads` ≠ không (gói mỏ neo), gói nhân phần thưởng Rebirth ×2/×3/×5 (giới hạn ngày), step-up, gói theo mốc kẹt (`trigger` ghi chung chung; điều kiện cụ thể do skill 11 viết trong `steps/11_journey/OfferTriggers.csv`), gói tháng nếu `monetization.subscription` = có.
3. **Shop** (`data/ShopProduct.csv`): danh mục sản phẩm theo tiền tệ của game; có bộ tham chiếu thì chép cấu trúc của bộ, `_source` từng dòng.
4. **Pass** (`data/Pass.csv`): độ dài mùa, XP mỗi level, số level, phần thưởng free/premium.
5. **VIP** (`data/VipTiers.csv`): ngưỡng chi tiêu và quyền lợi; giới hạn: không gói nào cho bỏ qua toàn bộ nội dung (theo `monetization.pressure`).
6. **Kiểm**: `value_per_usd` tăng dần theo giá; tỉ lệ gacha được công bố trong shop (yêu cầu store); mọi đường trả phí qua `RewardRouter.Grant`, phase 1 chỉ là chỗ móc nếu `monetization.phase1_live` = chỉ chỗ móc.
7. Viết `steps/09_monetization/monetization.md` (bảng giá, logic giá trị, rủi ro); `python3 $ROOT/scripts/validate.py`, `python3 $ROOT/scripts/export_xlsx.py --book Monetization`, `python3 $ROOT/scripts/studio_state.py done monetization`.

## Đầu ra

`$D/data/{IAPPacks,ShopProduct,Pass,VipTiers}.csv`, `$D/steps/09_monetization/monetization.md`, `$D/output/excel/Monetization.xlsx`.

## Cổng

Giá trị/đô tăng theo bậc giá; có gói nạp đầu, gói nhân Rebirth, pass (và bỏ QC nếu chọn); validate không ERROR.
