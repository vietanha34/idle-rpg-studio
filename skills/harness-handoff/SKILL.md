---
name: harness-handoff
description: Viết tech spec và chia GDD game Idle RPG thành các phase, mỗi phase một prompt cho đội phát triển hoặc harness agent (nguồn sự thật, ràng buộc cứng, bảng đổi tên, việc làm, test, báo cáo), kèm gói nguồn. Bước tuỳ chọn 17: chạy khi người dùng gõ /idle:handoff hoặc chọn xuất sau khi xong thiết kế.
---

# 17 · harness-handoff: tech spec và prompt phase

`$ROOT` = hai cấp trên thư mục file này. `$D` = thư mục thiết kế hiện tại. `$REF` = bộ tham chiếu (`python3 $ROOT/scripts/ref.py path`; trống = không dùng; xem `rules.md` §1). Đây là **điểm duyệt**.

## Đọc trước

- `$ROOT/references/rules.md`, `$ROOT/references/prompt_phase_template.md` (khung mặc định; bộ tham chiếu có `prompt_template` thì dùng khung đó).
- `$D/output/gdd/*`, `$D/data/*.csv`, `$D/steps/06_formulas/rules_ref.py`, `cases.json`, `$D/glossary.yaml`, `$D/steps/01_vision/answers.yaml` (`production.*`).
- Bộ tham chiếu (nếu có): ghi chú `python3 $ROOT/scripts/ref.py note harness-handoff` và các file ghi chú đó chỉ tới.

## Các bước

1. **Tech spec** (`output/handoff/tech_spec.md`): engine (`production.engine`, `engine_detail`, `engine_suggested`) và nền tảng; nếu vẫn "không gắn engine" thì viết spec không phụ thuộc engine (dữ liệu JSON, vòng tick, save JSON) kèm bảng so sánh 2–3 engine đề xuất và cách ánh xạ (scene, prefab/node, asset); pipeline CSV → dữ liệu runtime (ScriptableObject/JSON, `tools/gen_balance.py` + test parity với `rules_ref.py`); số lớn; save và migration (`production.save`); remote config (khóa từ `steps/13_analytics/remote_config.csv`); `RewardRouter.Grant` cho mọi đường quảng cáo/IAP, tắt bằng cờ; analytics (event từ `steps/13_analytics/events.csv`, SDK `production.analytics_sdk`); cấu trúc module.
2. **Chia phase**: phase 1 = `production.phase1_scope` (trừ `production.phase1_out`); các phase sau theo thứ tự mở tính năng trong `ContentsOpen.csv` và giá trị với người chơi. Mỗi phase: phạm vi, bảng dữ liệu dùng, tiêu chí nghiệm thu, thứ không được làm.
3. **Gói nguồn** (`output/handoff/pack/`): sao chép `data/*.csv` phase cần (byte-for-byte), `steps/06_formulas/rules_ref.py` + `cases.json`, các tab GDD liên quan, `steps/14_art/` cần cho phase, và `START_HERE.md` (thứ tự đọc, nguồn nào thắng, bảng đổi tên, thứ không lấy). Có bộ tham chiếu và prompt cần link tới file nguồn gốc: kèm các file đó (hoặc ghi đường dẫn để đội tự chép), theo ghi chú của bộ.
4. **Prompt mỗi phase** (`output/handoff/prompt_phaseN.md`) theo khung: tiêu đề + đoạn mục tiêu; Nguồn sự thật (đường dẫn trong pack, nguồn cho từng cơ chế); Ràng buộc cứng (không đổi công thức/hằng, ghi nguồn trong comment code, không đổi số phase trước, không tiền tệ mới, không tên/asset gốc, quảng cáo/IAP qua `RewardRouter`, PROPOSED phải liệt kê đầu báo cáo); Việc cần làm theo thứ tự; Test (parity với `cases.json`, EditMode, chạy simulator nếu đổi bảng); Định dạng báo cáo; Việc không được làm; Khi nào dừng để hỏi.
5. Tự rà prompt: mỗi cơ chế trong phạm vi có nguồn; không hằng số nào nằm trong prompt mà thiếu trong CSV; tên đều theo glossary.
6. Đưa người dùng xem `prompt_phase1.md` (tóm tắt 5 dòng + đường dẫn). `python3 $ROOT/scripts/studio_state.py done harness-handoff`; duyệt → `approve harness-handoff`.

## Đầu ra

`$D/output/handoff/tech_spec.md`, `output/handoff/START_HERE.md`, `output/handoff/pack/`, `output/handoff/prompt_phase1.md` … `prompt_phaseN.md`.

## Cổng

Người dùng duyệt prompt phase 1.
