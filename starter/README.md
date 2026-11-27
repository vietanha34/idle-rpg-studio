# Bộ khởi đầu (starter)

Mỗi thư mục con là bộ khởi đầu của một kiểu game (`starter:` trong `references/genres.yaml`). Bộ có cùng định
dạng với bộ tham chiếu (`ref.yaml`, `model.rules_ref`, `tables`), nhưng:

- mọi số là PROPOSED: đường cong idle thông dụng, không lấy từ game nào;
- số đã chỉnh để hồ sơ `f2p_active` qua cổng mốc mặc định của `templates/sim/` (mua đầu, mở Rebirth, Rebirth đầu)
  và vẫn tiến đều tới ngày 30 (`tests/test_ref_and_sim.py` kiểm điều này);
- không phải nguồn: thiết kế dùng số của bộ khởi đầu thì cột `_source` vẫn ghi `PROPOSED: <lý do>`.

Được dùng khi:

1. Skill 06 (formulas) chưa có bộ tham chiếu cùng kiểu: chép `rules_ref.py` và `cases.json` làm điểm bắt đầu.
2. Simulator chạy khi game chưa có `rules_ref.py` hoặc bảng (`Weapon.csv`, `WaveInfo.csv`): phần thiếu lấy từ đây,
   sim in dòng `[sim] ...` để biết.

| Kiểu | Thư mục | Ghi chú |
| --- | --- | --- |
| `defense_shooter` | `defense_shooter/` | rules_ref.py (giao kèo `scripts/default_model.py`), `weapon.csv` 13 bậc × 3 mẫu, `wave.csv` 60 stage |
| `resource_depletion` | không có | `scripts/depletion_model.py` đã có công thức mặc định, số nằm trong `templates/sim/sim_config_depletion.yaml` |

Kiểm một bộ: `python3 scripts/ref.py check starter/defense_shooter --sim`.

Muốn có số thật thay cho số PROPOSED: tạo bộ tham chiếu theo `references/ref_pack_spec.md` (khung `templates/ref_pack/`), tự làm hoặc nhờ REA RE một game tương tự (`python3 scripts/ref.py rea-request --game "<tên>" --genre <id>`).
