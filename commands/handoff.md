---
description: Xuất gói bàn giao cho đội dev/harness (tech spec, START_HERE, prompt từng phase, pack) từ thiết kế đã xong. Bước tuỳ chọn, chạy khi cần.
---

Chạy skill `harness-handoff` của plugin `idle` (`skills/harness-handoff/SKILL.md`, bước 17) cho thư mục thiết kế hiện tại.

Trước khi chạy: `python3 <plugin>/scripts/studio_state.py status`. Nếu còn bước bắt buộc 01–16 chưa `done` hoặc đang `stale`, báo người dùng và hỏi có chạy các bước đó trước không. Tham số người dùng gõ thêm (ví dụ số phase, đội làm) đưa vào làm yêu cầu cho skill: $ARGUMENTS
