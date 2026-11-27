# Quy tắc chung của bộ skill `idle`

Mọi skill trong plugin đọc file này trước khi làm việc. Khi file này và một SKILL.md khác nhau, file này thắng; khi người dùng nói khác trong phiên, người dùng thắng.

- `$ROOT` = thư mục gốc plugin (hai cấp trên thư mục của SKILL.md đang chạy).
- `$D` = thư mục thiết kế của game đang làm, mặc định `design/<slug>/` trong repo của game (đọc `design/.current` để biết slug). Bố cục: `output/` (kết quả cuối: `gdd/`, `excel/`, `handoff/`), `data/` (CSV, nguồn sự thật), `steps/NN_<bước>/` (nháp của từng bước), `decisions.md`, `glossary.yaml`, `.studio/` (state.json, khoá, nháp quyết định). Không tạo thư mục khác ở gốc `$D`.
- `$REF` = bộ tham chiếu đang dùng: `python3 $ROOT/scripts/ref.py path` (trống = không dùng).

## 1. Bộ tham chiếu

Bộ tham chiếu là một thư mục (hoặc zip) có `ref.yaml` ở gốc, chứa công thức, hằng số, bảng số và ghi chú của một game mẫu đã phân tích. Plugin không kèm bộ nào; skill 01 hỏi người dùng đường dẫn và ghi vào `design/.ref` (`ref.py set <path>`), hoặc người dùng đặt biến môi trường `IDLE_REF`.

Khi có `$REF`:

1. Đọc `$REF/ref.yaml` (bản kê). `python3 $ROOT/scripts/ref.py show` in tóm tắt.
2. Đọc file `rules` của bộ (quy tắc riêng: thứ tự nguồn, cách ghi nguồn, nhãn tin cậy). Nó bổ sung cho file này.
3. Mỗi skill đọc `$REF/<notes_dir>/<skill>.md` nếu có (`ref.py note <skill>` in đường dẫn). Về **dữ liệu của game mẫu** (file nguồn, số giữ nguyên, cột cần chép, luật cơ chế), ghi chú thắng SKILL.md. Về **quy trình** (thứ tự bước, file được ghi, nháp decisions, chế độ chạy song song, cổng), SKILL.md và file này thắng.
4. Mức bám theo `reference.strictness` trong `$D/steps/01_vision/answers.yaml`:
   - **Giữ nguyên**: công thức và hằng số lấy nguyên từ bộ, không làm tròn, đổi tỉ lệ hay "cải tiến". Muốn đổi thì ghi D-entry đề xuất và hỏi người dùng.
   - **Giữ khung**: giữ cấu trúc công thức và bảng; được chỉnh số, mỗi số chỉnh có D-entry.
   - **Chỉ tham khảo**: lấy ý tưởng; mọi số là của game, ghi PROPOSED kèm lý do.
5. Chỉ lấy từ bộ những phần có trong `reference.borrow`.
6. `genre` của bộ (một id hoặc danh sách id; thiếu = `defense_shooter`) không chứa `gameplay.genre` của game: công thức và bảng số của bộ chỉ dùng như "Chỉ tham khảo", dù `strictness` là gì; simulator dùng model của kiểu game, không dùng `model.rules_ref` của bộ. Nêu điều này khi phỏng vấn.

Không có `$REF` (hoặc bộ khác kiểu game): thiết kế từ nguyên tắc trong `$ROOT/references/handbook.md`; mọi số là PROPOSED có lý do, simulator (skill 10) là nơi kiểm chứng. Kiểu game có **bộ khởi đầu** (`starter` trong `references/genres.yaml`, `python3 $ROOT/scripts/ref.py starter --genre <id>`): rules_ref.py và bảng mẫu đã chỉnh cho mốc mặc định, mọi số PROPOSED, không lấy từ game nào. Skill 06 bắt đầu từ bản sao của nó; simulator tự dùng nó cho phần game chưa có. Bộ khởi đầu không phải bộ tham chiếu: không ghi nó làm nguồn, cột `_source` vẫn là `PROPOSED: <lý do>`.

Chưa có bộ cùng kiểu game, người dùng có thể nhờ REA (plugin reverse engineering, cấu hình ở `$ROOT/references/rea.yaml`) phân tích một game tương tự và xuất bộ theo chuẩn `$ROOT/references/ref_pack_spec.md` (khung: `$ROOT/templates/ref_pack/`; yêu cầu: `ref.py rea-request`; đã cài chưa: `ref.py rea-status`). Bộ đạt khi `ref.py check <bộ> --sim` không có `ERR`. Trong lúc chờ, thiết kế chạy bằng bộ khởi đầu; bộ về thì `ref.py set` và chạy lại từ bước 06. Bộ do REA xuất cũng là private, không commit vào repo công khai, và chỉ để lấy cấu trúc và cảm giác số (§4).

Mỗi số, mỗi quy tắc ghi nguồn. Trong CSV, nguồn nằm ở cột `_source` (dạng do file `rules` của bộ quy định, ví dụ `<file> <cột> <dòng>` hoặc `<hàm> <địa chỉ>`).

## 2. Giá trị chưa có nguồn → PROPOSED

1. Tìm trước trong bộ tham chiếu (nếu có) theo chỉ dẫn của file `rules` của bộ.
2. Không thấy: đặt thành hằng có tên, chọn giá trị khởi điểm có lý do, `_source` = `PROPOSED: <lý do>; real value in <nơi có thể chứa giá trị thật, nếu biết>`.
3. Ghi vào đầu `$D/decisions.md` mục "PROPOSED chờ duyệt". Không bao giờ trình bày số đoán là số đã kiểm chứng.

## 3. Nhãn tin cậy

Dùng nhãn của bộ tham chiếu nếu bộ có. Mặc định: ✅ đã đối chiếu nhiều nguồn, ☑️ đọc một lần, 🟢 dữ liệu, 🔵 tính ra, 🟠 suy luận. Trong code tham chiếu: [S] đọc từ code, [D] từ dữ liệu, [I] suy luận, [P] đề xuất. 🟠/[I] dùng cách đọc đã nêu và ghi một D-entry.

## 4. Game phải nguyên bản

- Lấy cơ chế và con số. Không lấy tên, nhân vật, art, lời thoại, cốt truyện, key asset hay chữ hiển thị của game tham chiếu.
- Mọi tên trong game đi qua `$D/glossary.yaml` (thuật ngữ gốc → tên game). Tên gốc chỉ được xuất hiện trong cột `_source`, trong `glossary.yaml` và trong ghi chú nguồn.
- `scripts/originality_scan.py` chặn file còn tên gốc (đọc mục `originality` của `ref.yaml` và `banned_extra` của glossary).

## 5. Mặc định của studio

Đọc `$ROOT/references/studio_defaults.yaml`. Skill 01 xác nhận từng mục với người dùng; các skill sau dùng giá trị trong `answers.yaml`.

## 6. Dữ liệu và trao đổi giữa skill

- CSV trong `$D/data/` là nguồn sự thật cho mọi bảng số. File `.xlsx` trong `$D/output/excel/` sinh bằng `scripts/export_xlsx.py`, không sửa tay; nếu người dùng sửa Excel thì chạy `scripts/import_xlsx.py` để đọc ngược và xem khác biệt trước khi ghi.
- Schema mọi bảng nằm trong `$ROOT/templates/schemas.yaml`. Bảng mới phải thêm schema trước khi ghi.
- Sau khi ghi xong, skill chạy `python3 $ROOT/scripts/studio_state.py done <skill> --design $D` để ghi hash đầu ra; skill 00 dùng hash để đánh dấu bước lỗi thời.
- Không đổi số của một bước đã chốt (`.studio/state.json` status `done` và đã duyệt). Bước sau chỉ làm được khi đổi số bước trước → dừng, ghi D-entry, hỏi người dùng.

## 7. Cách hỏi người dùng

- Dùng công cụ hỏi trắc nghiệm của Claude Code (AskUserQuestion) khi có; mỗi lượt tối đa 4 câu, luôn có lựa chọn đề xuất đặt đầu tiên, kèm "(Đề xuất)".
- Tài liệu thiết kế viết tiếng Việt; định danh, tên cột, khóa, code viết tiếng Anh không dấu.
- Ở các điểm duyệt (sau 01, sau 06, sau 10, trước khi giao 17) phải dừng và chờ người dùng đồng ý.

## 8. Nhật ký quyết định

`$D/decisions.md` có hai phần: "PROPOSED chờ duyệt" (đầu file) và "D-entry" (đánh số D-001, D-002...). Mỗi D-entry: ngày, skill, quyết định, lý do, nguồn, ai duyệt.

**Skill không ghi thẳng vào `decisions.md`.** Mọi chỗ SKILL.md nói "ghi vào decisions.md" nghĩa là ghi vào nháp `$D/.studio/decisions/<skill>.md` theo mẫu `$D/.studio/decisions/_mau.md.txt`:

```markdown
## PROPOSED
| Hằng / quy tắc | Giá trị đề xuất | Lý do | Giá trị thật có thể nằm ở | Skill |
| crit_chance | 5% | chưa có nguồn | - | arsenal |
## D
- 2026-11-27 · arsenal · giữ 13 bậc · theo bộ tham chiếu · <nguồn> · chờ duyệt
```

D-entry trong nháp không ghi số. `studio_state.py done <skill>` gộp nháp của bước đó vào `decisions.md` (có khoá file), đánh số D-xxx tiếp theo, rồi chuyển nháp vào `.studio/decisions/merged/`. Nhờ vậy nhiều bước chạy song song không ghi đè hay trùng số của nhau.

## 9. Chạy song song

Khi skill chạy như một subagent (skill 00 giao ở chế độ `parallel` hoặc `max`):

- Không hỏi người dùng. Gặp chỗ cần người dùng quyết định: chọn lựa chọn đề xuất, ghi D-entry "chờ duyệt", và nêu trong báo cáo cuối.
- Chỉ ghi các file trong `writes` của bước mình (`pipeline.yaml`) và nháp `.studio/decisions/<skill>.md`. Không sửa file của bước khác; thấy cần sửa thì nêu trong báo cáo.
- Xong thì chạy `studio_state.py done <skill>` và trả về báo cáo 5–10 dòng: file đã ghi, số PROPOSED mới, rủi ro, việc cần người dùng.

## 10. Kiểu game

`gameplay.genre` trong `$D/steps/01_vision/answers.yaml` (thiếu = `default` của `$ROOT/references/genres.yaml`, tức bắn phòng thủ). SKILL.md viết bằng thuật ngữ của kiểu bắn phòng thủ. Với kiểu khác:

1. Đọc SKILL.md theo bảng `terms` của kiểu (ví dụ "kẻ địch" = nút tài nguyên, "loại đạn" = kiểu khai thác). Tên cột trong schema giữ nguyên.
2. Đọc file `notes` của kiểu, mục `## <skill>`. Về cơ chế của kiểu game, ghi chú này thắng SKILL.md; về quy trình, SKILL.md thắng.
3. Simulator dùng `sim_model` và `sim_config` của kiểu.

Thứ tự áp: rules.md → SKILL.md → ghi chú kiểu game → ghi chú bộ tham chiếu (chỉ phần dữ liệu).
