# Yêu cầu REA: xuất bộ tham chiếu cho {game}

Gửi cho: REA (skill `{rea_skill}`, MCP server `{rea_mcp}`). Cài nếu chưa có: `{rea_install}`, rồi khởi động lại Claude Code. Kiểm sức khoẻ: `{rea_doctor}`.

## Việc cần làm

Reverse engineer game **{game}** (APK: `{apk_path}`, Unity/il2cpp) và xuất một bộ tham chiếu kiểu `{genre}` vào thư mục `{out_dir}`, đúng chuẩn `{plugin}/references/ref_pack_spec.md`. Bắt đầu bằng bản sao khung `{plugin}/templates/ref_pack/` (giữ tên file, điền nội dung).

Mục tiêu là cấu trúc công thức và đường cong số của game, không phải nội dung. Game thiết kế từ bộ này sẽ là game nguyên bản.

## File phải xuất

| File | Nội dung | Lấy từ |
| --- | --- | --- |
| `ref.yaml` | bản kê: `kind: idle_reference_pack`, `format: 1`, `name`, `description`, `genre: {genre}`, `rules`, `notes_dir`, `model.*`, `tables.*`, `originality.banned_terms`, khối `rea` (phiên bản game, sha256 APK, ngày) | tổng hợp |
| `rules.md` | thứ tự nguồn, định dạng `_source`, nhãn tin cậy, cách game làm tròn | tổng hợp |
| `model/rules_ref.py` | đủ hàm và hằng của giao kèo `{genre}` (spec §4); mỗi hằng, mỗi hàm có comment nguồn | hàm tính trong code (il2cpp dump, decompile), hằng trong code |
| `model/cases.json` | ca kiểm: hàm, đối số, kết quả của game gốc, `_source` (spec §5); ít nhất một ca cho mỗi hàm stage, nâng cấp, Rebirth | tính tay theo code gốc, log khi chạy game |
| `tables/weapon.csv`, `tables/wave.csv` | cột bắt buộc của spec §6 và cột `_source` | bảng config của game (ScriptableObject, JSON, CSV, asset bundle) |
| bảng khác trong `tables/` | gacha, shop, nhiệm vụ, lịch mở tính năng nếu tìm thấy | bảng config |
| `notes/<skill>.md` | ghi chú dữ liệu theo skill (spec §7) | tổng hợp |
| `model/sim_config.yaml` | tuỳ chọn: tham số nền cho simulator (bắt buộc với kiểu không có hàm bắt buộc nếu muốn sim dùng số của game) | hằng, bảng config |

Kiểu `{genre}` dùng model `{sim_model}` của plugin. Tên và chữ ký hàm: docstring file đó và spec §4.

## Lấy số từ đâu

1. **Hằng trong code**: giá trị literal trong hàm tính (hệ số tăng, giá gốc, trần, thời gian). Ghi `RE: <file>:<hàm>`.
2. **Bảng config**: dữ liệu theo dòng (vũ khí, wave, stage, gacha). Xuất nguyên số thô, không làm tròn, không đổi đơn vị mà không ghi. Ghi `RE: <bảng>:<cột>:<dòng>` hoặc một nguồn chung cho cả bảng.
3. **Công thức trong code**: viết lại thành hàm Python cùng thứ tự tính và cùng cách làm tròn. Chỗ không đọc được trọn thì viết gần đúng, gắn `[I]` và ghi trong `notes/formulas.md`.

## Đánh dấu nguồn và tin cậy

- `[V]` đã kiểm trong code gốc và có ca trong `cases.json` khớp; `[S]` đọc từ code một lần; `[D]` từ bảng config; `[I]` suy ra.
- Cột `_source` trong mọi CSV; trường `_source` trong mọi ca kiểm; comment nguồn cạnh mọi hằng và hàm trong `rules_ref.py`.
- Mọi tên riêng của game (tên game, nhân vật, vật phẩm, tiền tệ, chữ hiển thị) đưa vào `originality.banned_terms`. Tên gốc chỉ được xuất hiện trong `_source`, comment nguồn và `banned_terms`.

## Kiểm tới khi sạch

```bash
python3 {plugin}/scripts/ref.py check {out_dir} --genre {genre} --sim
```

Lặp lại tới khi không còn dòng `ERR` (thoát 0). Sửa `WARN` nếu được. `python3 {out_dir}/model/rules_ref.py` phải in mọi ca `PASS`.

## Ràng buộc

- Bộ là **private**. Không commit bộ, hay bất kỳ phần nào của nó, vào repo công khai (kể cả repo plugin `idle` và repo game). Giữ ở `{out_dir}` hoặc nơi riêng của người dùng.
- Không xuất art, âm thanh, lời thoại, key asset. Chỉ công thức, hằng, bảng số và ghi chú cơ chế.
- Chỉ phân tích bản APK người dùng có quyền dùng.

## Bàn giao

Báo lại: đường dẫn `{out_dir}`, kết quả dòng cuối của `ref.py check`, số ca `[V]` / tổng ca, các hàm còn `[I]`. Người dùng chạy `/idle:studio ref {out_dir}` để dùng bộ.
