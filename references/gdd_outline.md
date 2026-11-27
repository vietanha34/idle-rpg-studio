# Khung GDD (skill 16)

14 tab. Mỗi tab một file `$D/output/gdd/NN_<tên>.md`.

| Tab | File | Nội dung | Nguồn trong $D |
| --- | --- | --- | --- |
| 00 Tổng quan | `00_overview.md` | fantasy, 3 trụ cột, sáu khối, phạm vi, bảng trạng thái thiết kế, PROPOSED còn chờ | `steps/01_vision/*`, `.studio/state.json`, `decisions.md` |
| 01 Thế giới và cốt truyện | `01_world_story.md` | thế giới, phe phái, nhân vật, 10 chương, lời thoại chính | `steps/02_story/*` |
| 02 Core loop và nhịp chơi | `02_core_loop.md` | đại lượng sức mạnh, 3 vòng (mermaid), chế độ, lịch mở tính năng | `steps/03_loop/*`, `data/ContentsOpen.csv` |
| 03 Nhân vật | `03_heroes.md` | bốn trục, cách gộp, bảng tóm tắt | `steps/04_heroes/*`, `data/HeroAxis.csv` |
| 04 Vũ khí và gacha | `04_arsenal.md` | bậc, loại đạn, DPS theo bậc, skill/hiệu ứng, rút, gộp, bảo đảm | `steps/05_arsenal/*`, sheet Arsenal |
| 05 Công thức | `05_formulas.md` | mọi công thức (LaTeX), nguồn tham chiếu, nhãn tin cậy, PROPOSED | `steps/06_formulas/*` |
| 06 Tiến trình | `06_progression.md` | stage, wave, boss, Rebirth, chế độ phụ, offline | `steps/07_progression/*` |
| 07 Kinh tế và IAP | `07_economy_iap.md` | tiền tệ, nguồn/chỗ tiêu, quảng cáo, gói, shop, pass, VIP | `steps/08_economy/*`, `steps/09_monetization/*` |
| 08 Hành trình người chơi | `08_player_journey.md` | FTUE, kịch bản mở khoá và tân thủ (UnlockRules, OnboardingFlow, sơ đồ mermaid), dòng thời gian D0–D30, nạp lần đầu, mốc kẹt + cách gỡ, VIP, quay lại | `steps/11_journey/*` |
| 09 LiveOps | `09_liveops.md` | lịch 12 tuần, nhiệm vụ, pass, sự kiện, giữ chân | `steps/12_liveops/liveops.md`, `steps/12_liveops/LiveOpsCalendar.csv` |
| 10 Analytics | `10_analytics.md` | KPI, event, funnel, remote config, A/B | `steps/13_analytics/*` |
| 11 Art và audio | `11_art_audio.md` | art bible, màn hình, danh sách asset/âm thanh (tóm tắt) | `steps/14_art/*` |
| 12 Simulator và cân bằng | `12_simulator.md` | hồ sơ, kết quả mốc, điểm kẹt, giả định model, quy trình đổi bảng | `steps/10_sim/sim_report.md`, `steps/10_sim/out/*` |
| 13 Phụ lục dữ liệu | `13_data_appendix.md` | danh sách bảng, số dòng, workbook/sheet, glossary, D-entry | `data/*`, `glossary.yaml`, `decisions.md` |

Quy tắc: câu đầu mỗi tab là kết luận; bảng lớn trỏ tới `output/excel/GameData.xlsx`; tên theo glossary.
