---
name: interview
description: Phỏng vấn người dùng về phong cách chơi, phạm vi, kiếm tiền, cốt truyện để mở đầu thiết kế một game Idle RPG, xuất answers.yaml và brief 1 trang. Dùng ở bước 01 hoặc khi người dùng muốn đổi định hướng game.
---

# 01 · interview: phỏng vấn định hướng

`$ROOT` = hai cấp trên thư mục file này. `$D` = thư mục thiết kế hiện tại (`design/.current`). `$REF` = bộ tham chiếu (`python3 $ROOT/scripts/ref.py path`).

## Ngôn ngữ

Nhận ngôn ngữ từ các tin nhắn của người dùng. Tiếng Anh: đọc `$ROOT/references/interview.en.yaml` thay cho `interview.yaml` ở mọi chỗ dưới đây và hỏi bằng tiếng Anh ("(Đề xuất)" → "(Recommended)"; lựa chọn khớp theo vị trí, ví dụ "Theo bộ tham chiếu" ↔ "Per reference pack"). Khóa của answers.yaml giữ nguyên; giá trị ghi đúng nhãn của file ngôn ngữ đã dùng, và ghi `meta.language: en|vi` trong answers.yaml.

## Đọc trước

`$ROOT/references/rules.md`, `$ROOT/references/studio_defaults.yaml`, `$ROOT/references/interview.yaml`, `$ROOT/references/handbook.md` (mục "Sáu khối").
Nếu `$D/steps/01_vision/answers.yaml` đã có: đây là lần sửa. Chỉ hỏi lại các vòng người dùng muốn đổi.

## Các bước

1. **Mở đầu**: hỏi một câu tự do "Kể ý tưởng game trong 1–3 câu" (nếu người dùng đã kể trong lời gọi thì bỏ qua). Từ câu trả lời, điền sẵn các trường suy ra được (ví dụ "mèo phi công bảo vệ hành tinh lạ" → `story.hero`, `fantasy.player_role`).
2. **Kiểu game** (vòng `genre`): lựa chọn theo `label` trong `$ROOT/references/genres.yaml`. Ghi `gameplay.genre` = id của kiểu. Từ đây bỏ mọi câu nằm trong `skip_questions` của kiểu đó, và đọc ghi chú `notes` của kiểu (mục `## interview`). Không chắc kiểu nào thì chọn kiểu gần nhất và ghi D-entry.
3. **Bộ tham chiếu** (vòng `reference` của `interview.yaml`), trước mọi câu khác:
   - `python3 $ROOT/scripts/ref.py show`. Đã có bộ cùng kiểu game: lựa chọn đầu là "Giữ bộ đang dùng: <name> (Đề xuất)", rồi tới các lựa chọn dưới đây.
   - Chưa có bộ cùng kiểu game: hỏi câu `reference.use` một lần (AskUserQuestion), ba lựa chọn theo thứ tự của `interview.yaml`:
     1. **Dùng bộ khởi đầu (số PROPOSED, đi tiếp ngay)** (Đề xuất): `python3 $ROOT/scripts/ref.py none`; bỏ các câu con `reference.*`; ở các câu sau, bỏ lựa chọn "Theo bộ tham chiếu". Skill 06 và simulator tự dùng bộ khởi đầu của kiểu game (`ref.py starter --genre <id>`) hoặc công thức mặc định của model.
     2. **RE một game tương tự bằng REA**: hỏi `reference.rea_game` và `reference.rea_apk` cùng một lượt. Rồi:
        - `python3 $ROOT/scripts/ref.py rea-status`. `missing` hoặc `unknown`: đưa lệnh cài trong `$ROOT/references/rea.yaml` (`install`, mặc định `npx rea-agents@latest setup`), nhắc khởi động lại Claude Code sau khi cài, và yêu cầu engine trong `requirements`.
        - `python3 $ROOT/scripts/ref.py rea-request --game "<rea_game>" --genre <gameplay.genre> [--apk <rea_apk>]`: ghi `$D/.studio/rea_request.md` (yêu cầu theo chuẩn `$ROOT/references/ref_pack_spec.md`, thư mục xuất mặc định `~/idle-ref-packs/<slug>`, ngoài repo).
        - Phiên có tool `mcp__rea__*` hoặc skill `reverse-engineer-anything` (`skill` trong `rea.yaml`): gọi skill đó với nội dung `rea_request.md`, chạy nền nếu được. Không có: đưa người dùng đường dẫn `rea_request.md` để giao cho REA.
        - Trong lúc chờ, chạy tiếp như lựa chọn 1 (`ref.py none`, bộ khởi đầu). Ghi `meta.reference_pending: rea` và `meta.rea_request: <đường dẫn>` vào answers.yaml.
        - Khi bộ về: `ref.py set <thư mục xuất>` rồi `ref.py check --genre <gameplay.genre> --sim`; sạch thì xoá `meta.reference_pending` và đề nghị người dùng chạy lại từ bước 06 (`/idle:studio rerun formulas`).
     3. **Tôi đã có bộ tham chiếu (thư mục hoặc zip)**: hỏi `reference.path`, làm như mục dưới.
   - Người dùng đưa đường dẫn (thư mục hoặc zip): chạy `python3 $ROOT/scripts/ref.py set <đường dẫn>` ở gốc repo game. Lỗi "Không thấy ref.yaml" thì báo và hỏi lại. `set` in dòng `ERR` nếu bộ có lỗi: chạy `python3 $ROOT/scripts/ref.py check` (thêm `--genre <gameplay.genre>` khi đã biết), tóm tắt lỗi cho người dùng và hỏi dùng tiếp hay sửa bộ trước. Xong thì đọc `ref.yaml`, file `rules` và `ref.py note interview` của bộ.
   - So `genre` của bộ (dòng `genre:` trong `ref.py show`) với `gameplay.genre`. Khác nhau: nói rõ bộ chỉ dùng được như "Chỉ tham khảo" (`references/rules.md` §1.6), rồi hỏi câu `reference.use` như trên.
   - Mọi bộ (có sẵn hay do REA xuất) chỉ để lấy cấu trúc và cảm giác số; game vẫn phải nguyên bản (`references/rules.md` §4). Nói một dòng này khi người dùng chọn lựa chọn 2 hoặc 3.
   - Lựa chọn 2 và 3: hỏi tiếp `reference.strictness` và (chế độ sâu) `reference.borrow`. Ghi lựa chọn của `reference.use` vào answers.yaml như mọi câu khác.
4. **Chọn độ sâu**: hỏi một câu "Hỏi sâu (Đề xuất, khoảng 80 câu, 15–20 lượt)" / "Hỏi nhanh (chỉ câu `depth: core`, khoảng 45 câu)". Câu `deep` bị bỏ ở chế độ nhanh vẫn ghi giá trị `default` vào answers.yaml và đánh dấu `_defaulted` trong `meta`.
5. **Vòng 0 · Chuẩn studio, hỏi từng mục**: không gom thành một câu "Giữ chuẩn studio".
   - Câu `always_ask: true` (engine, phong cách art) luôn hỏi thành câu riêng trong mọi chế độ, kể cả Hỏi nhanh và khi có bộ tham chiếu. Không bao giờ ghi mặc định im lặng cho hai câu này.
   - Lựa chọn lấy từ `options`, mô tả từ `option_desc`. Người dùng tự nhập một tên trong `catalog` (ví dụ "Cocos Creator", "Voxel") thì nhận luôn, không hỏi lại.
   - `options: suggest`: Claude tự đưa 2–4 lựa chọn hợp với các câu đã trả lời, lựa chọn đầu là đề xuất kèm lý do một dòng. Engine "Không gắn engine": hỏi câu `production.engine_suggested` sau khi đã có `production.platforms` và `production.art_style`. Gợi ý theo bảng: web 3D → Three.js hoặc Babylon.js; web 2D → Phaser 3 hoặc PixiJS; mobile 3D → Unity 6; mobile/PC 2D, muốn mã nguồn mở → Godot 4; luôn có lựa chọn "Giữ không gắn engine tới bước bàn giao".
   - Ghi `production.art_style` = "<nhóm> · <kiểu con>" (ví dụ "Pixel art · 16-bit (sprite 32×32, 32–64 màu)") để các skill sau đọc một trường.
   - Mỗi câu `studio: true` là một câu riêng; lựa chọn đầu là giá trị chuẩn, ghi "(Đề xuất)".
   - Hỏi theo `group` (nền tảng, offline/Fever, kiếm tiền phase 1, art, đội làm và MVP), mỗi lượt một nhóm, tối đa 4 câu.
   - Phần `description` của mỗi lựa chọn dùng `why` của câu để người dùng hiểu hệ quả.
   - Người dùng đổi khỏi chuẩn studio: ghi D-entry vào `decisions.md` (lý do, ảnh hưởng tới skill nào theo `used_by`).
6. **Vòng 1–6** theo `interview.yaml`, cùng cách hỏi:
   - Mỗi lượt là một `group` của một vòng, tối đa 4 câu (AskUserQuestion). Đầu lượt nói một dòng vòng này để làm gì.
   - Lựa chọn mặc định đặt đầu, ghi "(Đề xuất)"; luôn cho tự nhập. `multi: true` thì bật chọn nhiều.
   - Bỏ câu đã điền ở bước 1. Câu `default: ask` không có đề xuất thì đưa 2–3 gợi ý cụ thể theo ý tưởng của người dùng (ví dụ mèo phi công → "Mèo cam phi công tàu trinh sát, tự tin hơi lố").
   - **Câu con** (`follow_up`): ngay sau khi có câu trả lời của câu cha, nếu `when` khớp (`when` là danh sách thì khớp một phần tử; hoặc `*`) thì đưa câu con vào lượt kế tiếp.
   - **Đào sâu câu tự do**: với mỗi câu trả lời tự nhập ngắn hơn 8 từ hoặc chung chung ("vui", "hay"), hỏi thêm đúng một câu "cụ thể hơn: ví dụ một khoảnh khắc trong game?" kèm 3 gợi ý.
   - Cuối mỗi vòng, tóm lại 2–3 dòng điều vừa chốt; người dùng sửa thì sửa ngay.
7. **Dò mâu thuẫn**: sau vòng 6, tìm tối đa 3 chỗ mâu thuẫn (ví dụ phiên 2–5 phút nhưng muốn truyện nhiều lời thoại; áp lực kiếm tiền "nhẹ" nhưng muốn VIP mạnh) và hỏi lại.
8. **Ghi `answers.yaml`**: đúng các `field` trong `interview.yaml` (dạng lồng nhau `fantasy: {player_role: ...}`), thêm `meta: {date, language, idea_text, depth, _defaulted: [...], studio_changed: [...]}`. Trường người dùng chọn mặc định vẫn ghi giá trị cụ thể.
9. **Viết `brief.md`** (1 trang, theo ngôn ngữ của người dùng):
   - Kiểu game (`gameplay.genre`) và một câu fantasy; 3 trụ cột trải nghiệm; người chơi mục tiêu; phiên chơi tiêu biểu.
   - Sáu khối (handbook): đại lượng sức mạnh dự kiến, kiểu đường cong (bám bộ tham chiếu nếu có), trục nhân vật, gacha, rebirth, bảng tách code.
   - Phạm vi phase 1 (`production.phase1_scope`) và những điều **không làm** (`production.phase1_out`, `fantasy.anti_goals`).
   - Bảng "lấy / tránh" từ `fantasy.references_take`; câu `fantasy.day1_quote` làm thước đo FTUE.
   - Mục "Bộ tham chiếu": tên bộ, mức bám, phần lấy (hoặc "không dùng: mọi số là đề xuất, simulator kiểm").
   - Mục "Khác chuẩn studio" nếu có.
   - Mục tiêu nhịp lấy từ handbook "Mục tiêu nhịp" (điều chỉnh theo `progression.rebirth_unlock`, `gameplay.session_minutes`).
10. Đọc lại brief cho người dùng bằng 5–8 dòng, hỏi duyệt.
11. Chạy `python3 $ROOT/scripts/studio_state.py done interview`. Người dùng duyệt → `studio_state.py approve interview`.

## Đầu ra

- `$D/steps/01_vision/answers.yaml`
- `$D/steps/01_vision/brief.md`

## Cổng

Mọi trường trong `interview.yaml` có giá trị (trừ trường người dùng chủ động bỏ trống và ghi lý do); người dùng duyệt brief.
