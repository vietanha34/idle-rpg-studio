---
name: simulator
description: Dựng và chạy simulator tiến trình 30 ngày cho game Idle RPG với nhiều hồ sơ người chơi (không trả tiền, trả ít, VIP), đo thời gian tới mốc, điểm kẹt, lợi Rebirth, so mục tiêu ±20%. Dùng ở bước 10, sau mọi lần đổi bảng số, hoặc khi người dùng hỏi simulator chạy thế nào, lấy số ở đâu (kể cả khi chưa có rules_ref.py hay bộ tham chiếu: dùng bộ khởi đầu, số PROPOSED).
---

# 10 · simulator: kiểm chứng con số

`$ROOT` = hai cấp trên thư mục file này. `$D` = thư mục thiết kế hiện tại. `$REF` = bộ tham chiếu (`python3 $ROOT/scripts/ref.py path`; trống = không dùng; xem `rules.md` §1). Đây là **điểm duyệt**.

## Đọc trước

- `$ROOT/references/rules.md`, `$ROOT/references/handbook.md` (mục tiêu nhịp, chính sách simulator, ngưỡng cảnh báo).
- `$ROOT/scripts/sim_core.py` (lõi, đọc docstring), `$ROOT/scripts/default_model.py` (model mặc định, đọc docstring: giao kèo với `rules_ref.py`), `$ROOT/templates/sim/*.yaml`.
- `$D/data/*.csv`, `$D/steps/06_formulas/rules_ref.py`, `$D/steps/01_vision/answers.yaml`, `$D/steps/01_vision/brief.md`.
- Bộ tham chiếu (nếu có): ghi chú `python3 $ROOT/scripts/ref.py note simulator` và các file ghi chú đó chỉ tới.

## Các bước

1. **Dựng** `$D/steps/10_sim/`:
   - Lần đầu: tra `gameplay.genre` trong `$ROOT/references/genres.yaml`, chép `sim_model` của kiểu đó (mặc định `scripts/default_model.py`) thành `$D/steps/10_sim/model.py`, `templates/sim/profiles.yaml` và `sim_config` của kiểu thành `$D/steps/10_sim/sim_config.yaml`.
   - Chỉnh `profiles.yaml` theo `answers.yaml`: `gameplay.session_minutes` và `gameplay.sessions_per_day` cho hồ sơ f2p_active/f2p_mid; `progression.rebirth_unlock` và `progression.d30_goal` cho `targets` trong `sim_config.yaml` (phút chơi tích cực, lấy thêm từ `brief.md`).
   - `sim_config.yaml` có `genre:` = `gameplay.genre`. Game chưa có `rules_ref.py` hoặc bảng (vd. `data/WaveInfo.csv`) thì sim lấy của bộ tham chiếu cùng kiểu, không có thì của bộ khởi đầu (`$ROOT/starter/<genre>/`, xem `$ROOT/starter/README.md`; kiểu `resource_depletion` và `hero_squad` dùng công thức mặc định của model), và in dòng `[sim] ...` cho biết; ghi điều đó vào báo cáo (số của bộ khởi đầu là PROPOSED).
   - `sim_config.yaml`: thay các hằng của game (đường cong nâng cấp, tốc bắn, giá rút, điểm danh...) bằng giá trị trong `Define.csv` / `formulas.md`, ghi nguồn bên cạnh. Có bộ tham chiếu thì `model.sim_config` của bộ là giá trị nền.
   - Mở `model.py`, kiểm từng chỗ `[I]` và `PROPOSED`: thay bằng công thức của game từ `steps/06_formulas/rules_ref.py`; chỗ nào vẫn xấp xỉ thì ghi D-entry. Game có cơ chế model chưa có (skill chủ động, pet, cây bonus...) thì thêm vào model, hàm nào cũng gọi `rules_ref.py` của game chứ không viết lại công thức.
2. **Sim chiến đấu** (khi có vũ khí/hiệu ứng mới hoặc đổi tốc bắn): viết `$D/steps/10_sim/combat_sim.py` (mô phỏng 2D theo khung hình: đạn trượt, quái lọt, thời gian hạ boss; bộ tham chiếu có thể kèm mẫu). Kết quả: hệ số "DPS thực / DPS lý thuyết" cho từng loại đạn, dùng làm `window_scale` hoặc hệ số trong model.
3. **Chạy** sim tiến trình ở gốc repo game: `python3 $ROOT/scripts/sim_core.py --model $D/steps/10_sim/model.py --profiles $D/steps/10_sim/profiles.yaml --config $D/steps/10_sim/sim_config.yaml --days 30 --out $D/steps/10_sim/out`. Mỗi hồ sơ chạy trong một tiến trình riêng (mặc định theo số CPU; `--jobs 1` để chạy tuần tự), không tốn thêm token. Kết quả: `milestones.csv`, `stuck_points.csv`, `timeline_*.csv`, `log_*.csv`, `summary.json`.
4. **Đo thêm** bằng script ngắn trên `timeline_*.csv` / `log_*.csv`: lợi Rebirth lần 1 (sức mạnh sau/trước, ngưỡng ≥ ×5), tỉ trọng nguồn sức mạnh (> 60% sau ngày 3 là cảnh báo), tiền cứng miễn phí/ngày, khoảng hụt tường mỗi stage (×1,5–×3).
5. **Biểu đồ** PNG (matplotlib nếu có): vị trí cao nhất theo phút chơi cho các hồ sơ; thời gian giữa hai lần mua theo giờ chơi; tiền cứng tích luỹ.
6. **Trang kết quả** `python3 $ROOT/scripts/sim_html.py $D/steps/10_sim/out` → `$D/steps/10_sim/sim_report.html` (một file, chạy offline, sáng/tối, đọc được trên điện thoại): cổng, bảng mốc × hồ sơ, biểu đồ vị trí theo phút chơi, trạng thái cuối, điểm kẹt. Có công cụ Artifact thì đăng trang này (riêng tư) và đưa link cho người dùng chia sẻ với đội; không thì chỉ đường dẫn file. Nhắc người dùng có thể chơi thử bằng `/idle:playground` (`python3 $ROOT/scripts/playground.py` → `$D/steps/10_sim/playground.html`).
7. **Báo cáo** `$D/steps/10_sim/sim_report.md`: bảng mốc × hồ sơ (thực tế, mục tiêu, lệch %), các điểm kẹt (vị trí, hồ sơ, nguyên nhân dự đoán: bảng nào/công thức nào), các chỗ model còn xấp xỉ, hồ sơ tràn số (`overflow_profiles`), kết luận qua/không qua cổng.
8. **Không qua cổng** (lệch > ±20% hoặc lợi Rebirth < ×5): chỉ ra bảng/hằng gây lệch và bước cần chạy lại (06, 07, 08 hoặc 09). Không tự sửa số có nguồn trong bộ tham chiếu; số PROPOSED được phép đề xuất giá trị mới, ghi D-entry.
9. **Sau mỗi lần đổi số** (bảng, hằng, công thức): `python3 $ROOT/scripts/sim_diff.py run` (lệnh `/idle:diff`) chụp kết quả cũ, chạy lại, so mốc trước/sau và liệt kê bước bị lỗi thời; dán phần tóm tắt vào `sim_report.md`.
10. `python3 $ROOT/scripts/studio_state.py done simulator`; người dùng duyệt báo cáo → `approve simulator`.

## Đầu ra

`$D/steps/10_sim/model.py`, `combat_sim.py` (nếu cần), `profiles.yaml`, `sim_config.yaml`, `out/*`, `sim_report.md`, `sim_report.html`, `diff.md` (khi chạy `/idle:diff`).

## Cổng

`summary.json` `gate.pass = true` cho hồ sơ kiểm mục tiêu; lợi Rebirth lần 1 ≥ ×5; người dùng duyệt.
