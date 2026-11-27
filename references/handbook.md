# Nguyên tắc thiết kế Idle RPG (tóm tắt cho skill)

Bản này dùng khi không có bộ tham chiếu, và làm khung chung khi có. Bộ tham chiếu có thể kèm `handbook` riêng với số liệu cụ thể (`ref.py get handbook`).

## Sáu khối của mọi idle RPG

| # | Khối | Câu hỏi thiết kế |
| --- | --- | --- |
| 1 | Một đại lượng sức mạnh | Người chơi nhìn một con số nào để biết mình mạnh hơn (DPS, thu nhập/giây...)? |
| 2 | Đường cong mũ + milestone | Giá tăng theo cấp nhanh hơn giá trị bao nhiêu; mốc nào nhảy bậc (×2, ×10)? Có softcap không? |
| 3 | Nhân vật nhiều trục | Những trục nào nhân, trục nào cộng (bậc vũ khí, cấp, skin, pet, tượng...)? |
| 4 | Gacha có bảo đảm | Pool, tỉ lệ, pity, nguồn bậc cao (rút hay gộp)? |
| 5 | Rebirth nhân hệ số | Mất gì, giữ gì, nhận tiền gì, nâng cấp vĩnh viễn nào? |
| 6 | Bảng tách khỏi code + remote | Mọi số nằm trong bảng, đổi được từ xa, có A/B? |

Gộp chỉ số: sát thương thường nhân qua các nguồn, tốc độ thường cộng; khi một nguồn đổi, tính lại toàn bộ chuỗi. Game cần kiểu số lớn (mantissa + exponent) khi giá trị vượt 1e308.

## Mục tiêu nhịp

| Mốc | Thời gian chơi tích cực | Ghi chú |
| --- | --- | --- |
| Lần mua đầu | dưới 10 s | nâng cấp đầu rất rẻ |
| Milestone đầu | 2–3 phút | lần nhảy bậc đầu tiên |
| Mở rebirth | 15–30 phút | thường ở stage 2–3 |
| Rebirth đầu | 1–2 giờ | lần đầu nhân khoảng ×10 sức mạnh |
| Tính năng thứ 5 mở | ngày 1 | |
| Cổng thời gian 24 h đầu | ngày 3–5 | |
| Interstitial bắt đầu | sau 3–4 hệ đã mở | |

## Chính sách simulator

- Mua: món có (Δ sức mạnh / giá) lớn nhất; dây chuyền thì ưu tiên khâu nghẽn.
- Rebirth: khi tiền rebirth nhận được ≥ k × tổng đang có, k = 1 (hoặc sau N lần thua liên tiếp).
- Quảng cáo: bật boost mỗi 4 h. Active: bật ngay khi hết cooldown.
- Không chơi: chạy công thức offline cho khoảng vắng mặt.
- Ba hồ sơ không trả tiền: tích cực (30 phút × 4 phiên/ngày), vừa (10 × 3), thấp (5 × 1). Hồ sơ trả tiền = cộng tiền cứng và hệ số IAP.

## Ngưỡng cảnh báo

| Chỉ số | Cách đo | Ngưỡng |
| --- | --- | --- |
| Thời gian giữa hai lần mua | trung vị theo từng giờ chơi | tăng quá ×3 trong 1 giờ |
| Thời gian tới mốc | từ log | lệch mục tiêu quá ±20% |
| Khoảng hụt tường | độ khó / sức mạnh mua được mỗi stage | dưới ×1,5 hoặc trên ×3 |
| Lợi rebirth | sức mạnh sau / trước | lần 1 dưới ×5 |
| Tỉ trọng nguồn sức mạnh | tích từng nhánh | một nguồn > 60% sau ngày 3 |
| Tiền cứng miễn phí/ngày | tổng nguồn | dưới 1 lượt gacha/ngày |

## Fit đường cong

1. log10(value[L+1]/value[L]) cho từng level. 2. Đoạn tỉ lệ hằng = segment, điểm nhảy = milestone. 3. So tỉ lệ cost/gain từng segment với mục tiêu. 4. Thời gian mua theo level phải hình răng cưa.

## Quy trình mỗi lần đổi bảng

Sửa sheet, export, validator pass → simulator ba hồ sơ, 7 ngày → so bảng mốc với bản trước, giải thích lệch > 10% → unit test công thức → đẩy remote cho nhóm A/B nhỏ → đọc retention D1/D3/D7 và thời gian tới mốc thật so với simulator.

## Tool sản xuất

Sheet balancing (P0), exporter + validator (P0), simulator (P0), thư viện số lớn (P0), cheat panel (P0), remote config + A/B (P1), bonus tree viewer (P1), save migration tester (P1), dashboard thời gian tới mốc thật vs simulator (P1), lịch LiveOps (P2).
