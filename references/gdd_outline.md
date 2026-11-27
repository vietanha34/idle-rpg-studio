# Khung GDD (skill 16)

14 tab. Mỗi tab một file `$D/gdd/NN_<tên>.md`.

| Tab | File | Nội dung | Nguồn trong $D |
| --- | --- | --- | --- |
| 00 Tổng quan | `00_overview.md` | fantasy, 3 trụ cột, sáu khối, phạm vi, bảng trạng thái thiết kế, PROPOSED còn chờ | `01_vision/*`, `state.json`, `decisions.md` |
| 01 Thế giới và cốt truyện | `01_world_story.md` | thế giới, phe phái, nhân vật, 10 chương, lời thoại chính | `02_story/*` |
| 02 Core loop và nhịp chơi | `02_core_loop.md` | đại lượng sức mạnh, 3 vòng (mermaid), chế độ, lịch mở tính năng | `03_loop/*`, `data/ContentsOpen.csv` |
| 03 Nhân vật | `03_heroes.md` | bốn trục, cách gộp, bảng tóm tắt | `04_heroes/*`, `data/HeroAxis.csv` |
| 04 Vũ khí và gacha | `04_arsenal.md` | bậc, loại đạn, DPS theo bậc, skill/hiệu ứng, rút, gộp, bảo đảm | `05_arsenal/*`, sheet Arsenal |
| 05 Công thức | `05_formulas.md` | mọi công thức (LaTeX), nguồn tham chiếu, nhãn tin cậy, PROPOSED | `06_formulas/*` |
| 06 Tiến trình | `06_progression.md` | stage, wave, boss, Rebirth, chế độ phụ, offline | `07_progression/*` |
| 07 Kinh tế và IAP | `07_economy_iap.md` | tiền tệ, nguồn/chỗ tiêu, quảng cáo, gói, shop, pass, VIP | `08_economy/*`, `09_monetization/*` |
| 08 Hành trình người chơi | `08_player_journey.md` | FTUE, dòng thời gian D0–D30, nạp lần đầu, mốc kẹt + cách gỡ, VIP, quay lại | `journey/*` |
| 09 LiveOps | `09_liveops.md` | lịch 12 tuần, nhiệm vụ, pass, sự kiện, giữ chân | `ops/liveops.md`, `ops/LiveOpsCalendar.csv` |
| 10 Analytics | `10_analytics.md` | KPI, event, funnel, remote config, A/B | `ops/*` |
| 11 Art và audio | `11_art_audio.md` | art bible, màn hình, danh sách asset/âm thanh (tóm tắt) | `art/*` |
| 12 Simulator và cân bằng | `12_simulator.md` | hồ sơ, kết quả mốc, điểm kẹt, giả định model, quy trình đổi bảng | `sim/sim_report.md`, `sim/out/*` |
| 13 Phụ lục dữ liệu | `13_data_appendix.md` | danh sách bảng, số dòng, workbook/sheet, glossary, D-entry | `data/*`, `glossary.yaml`, `decisions.md` |

Quy tắc: câu đầu mỗi tab là kết luận; bảng lớn trỏ tới `exports/GameData.xlsx`; tên theo glossary.
