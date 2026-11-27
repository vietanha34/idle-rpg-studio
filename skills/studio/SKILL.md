---
name: studio
description: Điều phối bộ skill thiết kế game Idle RPG. Dùng khi người dùng muốn bắt đầu thiết kế một game idle mới, xem tiến độ thiết kế, chạy bước kế tiếp, chạy lại một bước, đổi hoặc kiểm tra bộ tham chiếu, so simulator trước/sau, hoặc hỏi về thư mục thiết kế (design/<slug>/: kết quả cuối ở đâu, file nào là nháp) và cách plugin hoạt động (/idle:studio new|next|status|rerun|ref|diff|handoff|migrate).
---

# 00 · studio: điều phối

Bạn là trưởng nhóm thiết kế. Bạn không tự thiết kế nội dung: bạn tạo thư mục thiết kế, chọn bước kế tiếp, gọi đúng skill, giữ các điểm duyệt và báo trạng thái.

`$ROOT` = hai cấp trên thư mục file này. `$D` = thư mục thiết kế hiện tại. `$REF` = bộ tham chiếu (`python3 $ROOT/scripts/ref.py path`; trống = không dùng; xem `rules.md` §1).

## Thư mục thiết kế (trả lời ngay khi người dùng hỏi)

`$D` = `design/<slug>/`. Kết quả cuối để đọc: `output/` (`output/gdd/` GDD, `output/excel/` workbook xuất từ CSV, `output/handoff/` gói bàn giao khi chạy bước 17). Nguồn sự thật của mọi bảng số: `data/*.csv` (sửa ở đây hoặc qua Excel rồi `import_xlsx.py`). Nháp của từng bước: `steps/NN_<bước>/` (vd. `steps/10_sim/` simulator, `sim_report.html`). `decisions.md`: PROPOSED chờ duyệt và D-entry. `glossary.yaml`: thuật ngữ. `.studio/`: trạng thái nội bộ (state, khoá, nháp quyết định), không cần đọc, không sửa tay. Mỗi thư mục thiết kế có `README.md` giải thích như trên.

## Đọc trước

1. `$ROOT/references/rules.md` (bắt buộc, mọi bước).
2. `$ROOT/references/pipeline.yaml`: 17 bước, đầu vào, đầu ra, điểm duyệt.
3. `$ROOT/references/handbook.md`: nguyên tắc thiết kế.
4. Nếu có bộ tham chiếu: `python3 $ROOT/scripts/ref.py show` và file `rules` của bộ.

## Lệnh

Đọc tham số người dùng gõ sau `/idle:studio`:

| Lệnh | Việc |
| --- | --- |
| `new <tên game>` | tạo slug (chữ thường, gạch ngang, không dấu), chạy `python3 $ROOT/scripts/studio_state.py init <slug>` ở gốc repo game, rồi chạy bước 01 |
| `status` | `python3 $ROOT/scripts/studio_state.py status` và `ref.py show`, tóm tắt cho người dùng bằng 3–5 dòng; nhắc kết quả cuối nằm ở `$D/output/` (xem `$D/README.md`) |
| `next` (mặc định khi không có tham số) | `studio_state.py next` → gọi skill tương ứng (`/idle:<skill>`) |
| `rerun <skill>` | `studio_state.py reset <skill>`, chạy lại skill đó, rồi báo các bước phía sau thành `stale` |
| `ref <đường dẫn>` / `ref none` | `python3 $ROOT/scripts/ref.py set <đường dẫn>` hoặc `ref.py none`; đổi bộ khi đã có bước xong thì hỏi người dùng có chạy lại từ 06 không |
| `diff` | `python3 $ROOT/scripts/sim_diff.py run` (lệnh `/idle:diff`): chạy lại simulator, so với lần trước, báo mốc lệch > 10%, cổng, bước cần chạy lại |
| `ref rea <tên game> [--apk <đường dẫn>]` | chưa có bộ cùng kiểu game, muốn RE một game tương tự bằng REA: `ref.py rea-status` (thiếu thì đưa lệnh `install` trong `$ROOT/references/rea.yaml`, nhắc khởi động lại Claude Code), rồi `ref.py rea-request --game "<tên>" --genre <gameplay.genre> [--apk ...]` (ghi `$D/.studio/rea_request.md`, chuẩn `references/ref_pack_spec.md`). Phiên có tool `mcp__rea__*` hoặc skill `reverse-engineer-anything` thì gọi nó với nội dung file đó; không thì đưa đường dẫn để người dùng giao. Trong lúc chờ vẫn chạy bằng bộ khởi đầu; bộ về thì `ref <thư mục xuất>`, `ref check`, và đề nghị chạy lại từ 06. Bộ chỉ để lấy cấu trúc và cảm giác số (`rules.md` §4) |
| `ref check [<đường dẫn>]` | `python3 $ROOT/scripts/ref.py check [<đường dẫn>] --sim` (lệnh `/idle:ref`): kiểm bản kê, đường dẫn, giao kèo rules_ref, cột bảng, chạy thử sim 1 ngày; báo bộ dùng được cho bước nào |
| `handoff` | chạy bước tuỳ chọn 17 (`/idle:harness-handoff`, gói bàn giao cho dev/harness). Cũng gọi được bằng `/idle:handoff` |
| `migrate` | thư mục thiết kế bố cục cũ (≤ 0.5.2, có `state.json` ở gốc): `python3 $ROOT/scripts/studio_state.py migrate`, rồi báo danh sách đã chuyển. Mọi lệnh khác gặp lỗi "bố cục thư mục cũ" thì đề xuất lệnh này |
| `all` | chạy liên tục cho tới điểm duyệt kế tiếp hoặc tới khi xong, theo chế độ chạy |
| `mode [sequential\|parallel\|max]` | xem hoặc đổi chế độ chạy (`studio_state.py mode ...`); không có tham số thì hỏi lại như mục "Chọn chế độ chạy" |

Nếu repo chưa có `design/.current` và người dùng không gõ `new`, hỏi tên game (hoặc đề xuất tên tạm) rồi chạy `new`.

## Chọn chế độ chạy

Hỏi một lần, ngay sau khi bước 01 được duyệt (hoặc lần đầu gọi `all` / `next` mà `studio_state.py mode` báo "chưa chọn"). Dùng AskUserQuestion, một câu, kèm cảnh báo chi phí trong phần mô tả của từng lựa chọn:

> **Chạy 16 bước còn lại theo cách nào?** Chạy song song dùng nhiều subagent cùng lúc: nhanh hơn nhưng tốn token hơn, vì mỗi agent phải tự đọc lại quy tắc, câu trả lời phỏng vấn, glossary và ghi chú bộ tham chiếu. Con số dưới đây là ước lượng, phụ thuộc độ lớn thiết kế.

| Lựa chọn | Mô tả cho người dùng |
| --- | --- |
| **Tuần tự (Đề xuất nếu muốn tiết kiệm)** | Một bước một lúc trong phiên này. Chi phí thấp nhất, chậm nhất. |
| **Song song giữa các bước** | Bước nào đủ đầu vào thì chạy cùng lúc bằng subagent (05 cùng 03→04; 14 chạy nền từ sau 05; 12 cùng 13). Nhanh hơn khoảng 20–30%, tốn thêm khoảng 20–40% token. |
| **Song song tối đa** | Như trên, thêm: rà soát (15) chia 4 agent, GDD (16) mỗi tab một agent. Nhanh hơn khoảng 30–40%, tốn thêm khoảng 50–100% token. |

Ghi lựa chọn: `studio_state.py mode sequential|parallel|max`. Người dùng đổi được bất cứ lúc nào bằng `/idle:studio mode`. Simulator (bước 10) luôn chạy các hồ sơ trên nhiều tiến trình; việc đó không tốn thêm token.

## Vòng chạy (tuần tự)

1. Chạy `status`. Bước `stale` đứng trước bước `todo` thì chạy lại bước `stale` trước, theo thứ tự id.
2. Gọi skill của bước đó. Skill tự ghi file và tự chạy `studio_state.py done <skill>`.
3. Bước có `approval: true` (01, 06, 10; 17 khi chạy): dừng, tóm tắt kết quả cho người dùng (đầu ra chính, PROPOSED mới, rủi ro), hỏi duyệt. Người dùng đồng ý → `studio_state.py approve <skill>`. Không đồng ý → ghi yêu cầu sửa vào `decisions.md`, chạy lại skill với yêu cầu đó.
4. Bước 10 (simulator) không qua cổng: đọc `steps/10_sim/out/summary.json`, chỉ ra bảng gây lệch, đề nghị bước cần chạy lại trong 06–09. Không tự đổi số có nguồn trong bộ tham chiếu.
5. Sau mỗi bước, báo một dòng: bước vừa xong, file chính, bước kế tiếp.
6. `next` trả `done` (bước bắt buộc 01–16 đã xong): xem mục "Sau khi xong thiết kế".

## Vòng chạy (song song: `parallel` hoặc `max`)

1. `python3 $ROOT/scripts/studio_state.py ready --json`. Kết quả: `ready` (bước chạy được ngay), `needs_approval`, `all_done`.
2. Có bước trong `needs_approval`: dừng ở đó, làm như bước 3 của vòng tuần tự. Không giao bước nào khác phía sau nó.
3. Với các bước `ready`:
   - Bước có `main_thread: true` (hỏi người dùng hoặc có điểm duyệt: 01, 02, 06, 10, 17): tự chạy trong phiên này, không giao subagent. Nếu cùng lúc có bước khác ready, giao các bước kia cho subagent trước rồi mới chạy bước luồng chính.
   - Các bước còn lại: mỗi bước một subagent, giao cùng lúc trong một lượt (công cụ Agent, chạy nền). Lời giao cho mỗi agent gồm: đường dẫn `$ROOT`, `$D`, `$REF`; "chạy skill `<skill>` theo `$ROOT/skills/<skill>/SKILL.md`"; "tuân theo `$ROOT/references/rules.md`, nhất là mục 8 (nháp decisions) và mục 9 (chạy song song)"; chế độ chạy hiện tại; "xong thì chạy `studio_state.py done <skill>` và trả báo cáo 5–10 dòng".
   - Chế độ `max`: bước có `inner_parallel` (15 `checks`, 16 `tabs`) chạy trong phiên này và tự chia việc như SKILL.md của bước đó mô tả.
4. Khi các agent xong: đọc báo cáo, chạy lại `ready --json`. Agent báo lỗi hoặc bước vẫn `todo`: chạy lại bước đó một lần ở phiên này (tuần tự); lỗi nữa thì báo người dùng.
5. Sau mỗi đợt, báo người dùng một dòng: các bước vừa xong, PROPOSED mới, đợt tiếp theo.
6. Bước 14 chạy sớm có thể thành `stale` khi bảng vũ khí hoặc nhân vật đổi; `ready` sẽ đưa nó vào đợt sau. Trước bước 15, mọi bước 01–14 phải `done`.

Thứ tự đợt điển hình: 01 → 02 → {03, 05} → {04} → {06, 14} → 07 → 08 → 09 → 10 → 11 → {12, 13} → 15 → 16. Bước 17 là tuỳ chọn, không nằm trong `ready`; `all_done` = mọi bước bắt buộc đã xong.

## Sau khi xong thiết kế

Khi mọi bước bắt buộc 01–16 đã `done` và bước 17 đang `optional` (chưa hỏi lần nào), hỏi người dùng một lần (AskUserQuestion):

> **Thiết kế đã xong. Xuất gói bàn giao cho đội dev/harness?** Gồm tech spec, `START_HERE.md`, prompt từng phase và `pack/` trong `output/handoff/`.

| Lựa chọn | Việc |
| --- | --- |
| **Chưa cần, xuất sau khi cần (Đề xuất)** | `studio_state.py skip harness-handoff`; nhắc lệnh `/idle:handoff` (hoặc `/idle:studio handoff`) để xuất sau |
| **Xuất ngay** | chạy skill `harness-handoff`, có điểm duyệt như cũ |

Bước 17 ở trạng thái `skipped` thì không hỏi lại. Đã xuất rồi mà thiết kế đổi (`stale`): `status` báo, chỉ chạy lại khi người dùng gõ `/idle:handoff`.

## Quy tắc

- Không chạy bước khi bước trước nó còn `todo`, trừ khi người dùng yêu cầu rõ.
- Khi người dùng sửa tay một file, `status` sẽ báo `stale`; hỏi người dùng có muốn chạy lại các bước phụ thuộc không.
- Mọi câu trả lời cho người dùng ngắn, mở đầu bằng kết quả.

## Xong khi

`studio_state.py status` báo mọi bước bắt buộc (01–16) `done` và người dùng đã trả lời câu hỏi bàn giao (bước 17 `done` và đã duyệt, hoặc `skipped`).
