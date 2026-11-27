# Thư mục thiết kế game

Đọc ở đây trước. Bố cục do plugin `idle` (idle-rpg-studio) tạo.

## Kết quả cuối (đọc)

| Đường dẫn | Là gì | Bước tạo |
| --- | --- | --- |
| `output/gdd/00_overview.md` | GDD hoàn chỉnh, bắt đầu từ tab 00 (có bảng trạng thái và số còn chờ duyệt) | 16 |
| `output/excel/GameData.xlsx` | mọi bảng số trong một file Excel; dòng vàng là số đề xuất chưa chốt | 16 |
| `output/handoff/START_HERE.md` | gói giao cho đội dev/harness: tech spec, prompt từng phase, `pack/` | 17 |
| `decisions.md` | quyết định đã chốt và số đề xuất chờ duyệt | mọi bước |
| `glossary.yaml` | bảng tên trong game (thuật ngữ gốc → tên game) | 02 |

## Nguồn sự thật (sửa ở đây)

`data/*.csv`: mọi bảng số. `output/excel/` sinh lại từ đây (`export_xlsx.py`); sửa Excel thì chạy `import_xlsx.py` để đưa về CSV. `output/handoff/pack/` là bản chụp để giao, không sửa.

## Nháp từng bước (thường không cần mở; GDD đã gộp)

| Thư mục | Bước |
| --- | --- |
| `steps/01_vision` | phỏng vấn, brief |
| `steps/02_story` | thế giới, nhân vật, lời thoại |
| `steps/03_loop` | vòng chơi lõi |
| `steps/04_heroes` | hệ nhân vật |
| `steps/05_arsenal` | vũ khí, gacha |
| `steps/06_formulas` | công thức, `rules_ref.py` |
| `steps/07_progression` | tiến trình |
| `steps/08_economy` | kinh tế |
| `steps/09_monetization` | kiếm tiền |
| `steps/10_sim` | simulator; `sim_report.md` là kết quả |
| `steps/11_journey` | hành trình người chơi |
| `steps/12_liveops` | LiveOps |
| `steps/13_analytics` | KPI, event, remote config, A/B |
| `steps/14_art` | art và audio brief |
| `steps/15_review` | rà soát thiết kế |

`.studio/` là trạng thái nội bộ (state.json, nháp quyết định), không cần đọc. Xem tiến độ: `/idle:studio status`.
