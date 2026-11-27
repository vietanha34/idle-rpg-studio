---
name: formulas
description: Lập sổ công thức cho game Idle RPG, mỗi công thức có nguồn và nhãn tin cậy, xuất Define.csv, model tham chiếu rules_ref.py chạy được và cases.json để test. Dùng ở bước 06 hoặc khi thêm/đổi một công thức, hằng số.
---

# 06 · formulas: sổ công thức và model tham chiếu

`$ROOT` = hai cấp trên thư mục file này. `$D` = thư mục thiết kế hiện tại. `$REF` = bộ tham chiếu (`python3 $ROOT/scripts/ref.py path`; trống = không dùng; xem `rules.md` §1). Đây là **điểm duyệt**.

## Đọc trước

- `$ROOT/references/rules.md` (mục 1–3 bắt buộc), `$ROOT/references/handbook.md` (khối 2, fit đường cong).
- `$D/steps/03_loop/core_loop.md`, `$D/data/*.csv` của bước 04–05, `$D/glossary.yaml`, `$D/steps/01_vision/answers.yaml` (`reference.*`).
- Bộ tham chiếu (nếu có): ghi chú `python3 $ROOT/scripts/ref.py note formulas` và các file ghi chú đó chỉ tới.
- Có bộ tham chiếu: `tables.constants`, `model.rules_ref`, `model.cases` (`ref.py get ...`), file `rules` của bộ (thứ tự nguồn).

## Các bước

1. **Danh mục công thức** game cần, nhóm theo: chiến đấu (chuỗi sát thương, crit, tốc bắn, đạn từng loại), tiến trình (giá và giá trị các nâng cấp, softcap, HP/tiền stage, boss, lùi level), Rebirth (phần thưởng, giá và giá trị nâng cấp vĩnh viễn), mở tính năng, offline, gacha/gộp, kinh tế (nguồn tiền cứng).
2. Với mỗi công thức, ghi vào `steps/06_formulas/formulas.md` một mục: tên game (glossary), nguồn (hàm/file trong bộ tham chiếu, hoặc PROPOSED), nhãn tin cậy, biểu thức (khối ```latex), hằng số dùng (khóa Define), cách làm tròn, ví dụ số. Công thức không có nguồn → PROPOSED, ghi vào `decisions.md`.
3. **Define.csv** của game: mọi hằng game dùng, `key` đặt theo tên game, `_source` = khóa trong bảng hằng của bộ tham chiếu hoặc PROPOSED. Mức chỉnh số theo `reference.strictness`.
4. **rules_ref.py** của game (`steps/06_formulas/rules_ref.py`): có bộ tham chiếu cùng kiểu game thì bắt đầu bằng bản sao `model.rules_ref` của bộ, đổi tên hàm/biến theo glossary nếu cần nhưng giữ comment nguồn; không có thì bắt đầu bằng bản sao `rules_ref.py` và `cases.json` của bộ khởi đầu (`python3 $ROOT/scripts/ref.py starter --genre <gameplay.genre>`; kiểu không có bộ khởi đầu thì viết mới theo docstring model của kiểu), thay hằng bằng số của game, mọi số vẫn PROPOSED. Hàm cho công thức mới gắn `[P]`. Giữ đúng giao kèo hàm mà `$ROOT/scripts/default_model.py` dùng (docstring của file đó) để simulator chạy được.
5. **cases.json** (`steps/06_formulas/cases.json`): giữ mọi ca của bộ tham chiếu (đổi tên trường nếu đổi tên hàm), thêm ít nhất một ca cho mỗi công thức mới. Chạy `python3 $D/steps/06_formulas/rules_ref.py`: phải PASS hết (N/A được phép với ca bộ ghi N/A).
6. Tóm tắt cho người dùng: số công thức, bao nhiêu ✅/☑️/🟢/🟠, danh sách PROPOSED cần duyệt (bảng trong `decisions.md`). Chờ duyệt.
7. `python3 $ROOT/scripts/validate.py --table Define`, `python3 $ROOT/scripts/studio_state.py done formulas`; người dùng duyệt → `studio_state.py approve formulas`.

## Đầu ra

`$D/steps/06_formulas/formulas.md`, `rules_ref.py`, `cases.json`; `$D/data/Define.csv`.

## Cổng

`rules_ref.py` PASS mọi ca; mọi số có nguồn hoặc PROPOSED; người dùng duyệt danh sách PROPOSED.
