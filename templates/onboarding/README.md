# Mẫu kịch bản mở khoá và tân thủ

Hai bảng ví dụ cho kiểu `defense_shooter`, khớp bộ khởi đầu `starter/defense_shooter/rules_ref.py` (Draw mở ở stage 1 level 3, Rebirth ở stage 13 level 1, nâng cấp Power/AtkSpeed/Money, tiền cứng `hard`, giá rút 100). Mọi dòng là PROPOSED. Skill 11 (`player-journey`) chép hai file này rồi sửa theo game.

## Hai bảng

- `UnlockRules.csv`: mỗi tính năng một dòng. `condition` là biểu thức mở khoá. `ui_before` là cách hiện trước khi mở: `hidden` (ẩn hẳn), `locked_hint` (nút khoá kèm gợi ý), `teaser` (cho xem trước). `used_when` là biểu thức "người chơi đã dùng". Bỏ trống thì suy theo tên: Draw là `draws > 0`, Merge là `merges > 0`, Rebirth là `rebirths > 0`, Summon là `summons > 0`, Upgrade là `purchases > 0`. `story_reason` giải thích mở khoá bằng cốt truyện. Mọi dòng của `data/ContentsOpen.csv` phải có luật ở đây.
- `OnboardingFlow.csv`: kịch bản tân thủ dạng máy trạng thái. Dòng đầu là bước đầu tiên. `next` là id bước tiếp theo (rỗng là hết). Bước bắt đầu khi `enter_when` đúng (rỗng là ngay khi tới lượt) và xong khi `done_when` đúng.

Các kiểu bước (`type`):

| Kiểu | Ý nghĩa |
| --- | --- |
| `dialog` | Hiện lời thoại. Xong ngay khi hiện, trừ khi có `done_when`. |
| `point` | Tay chỉ vào `target`. Xong khi `done_when` đúng. |
| `block` | Khoá mọi thứ trừ `target` tới khi `done_when` đúng. `max_min` là số phút tối đa, quá thì cảnh báo. |
| `choice` | Cho chọn. `choice_options` dạng `A=Hoả lực;B=Thu nhập`, `branches` dạng `A>path_power;B>path_income`. Lựa chọn ghi vào `choice.<id>`. |
| `reward` | Trao thưởng theo `sets`, dạng `state.hard+=300;flag.got_gift=1`. |
| `unlock` | Mở `feature.<target>`. |

`target` là id phần tử UI (`btn-upgrade-Power`, `btn-draw`, `btn-merge`, `btn-rebirth`) hoặc tên tính năng. `resume` là cách tiếp tục khi người chơi thoát giữa bước: `restart_step`, `continue` hoặc `skip_to:<id>`. `dialog_key` dạng `ftue.<id>`, `analytics_event` dạng `onb_<id>_done`.

Luồng mẫu: chào, khoá màn hình tới lần nâng cấp Power đầu, chọn hướng Hoả lực hoặc Thu nhập (hai nhánh hội tụ ở `reach_draw`), mở Draw và tặng 300 tiền cứng, rút, mở Merge, gộp, mở Rebirth, tái sinh lần đầu, rồi mở nhiệm vụ ngày (DailyQuest) từ ngày 2.

## Ngôn ngữ biểu thức

Dùng cho `condition`, `used_when`, `enter_when`, `done_when`.

- Vị trí: `reached(S, L)` đúng khi vị trí cao nhất từng đạt ≥ (stage S, level L) theo thứ tự từ điển. L mặc định là 1. Luật theo vị trí nên dùng hàm này, ví dụ Draw là `reached(1, 3)`, Rebirth là `reached(13)`. Viết `stage >= 1 AND level >= 3` là sai, vì nó trả sai khi đã sang stage 2 level 1.
- `stage`, `level`: vị trí cao nhất từng đạt, đếm từ 1, cùng nghĩa với ContentsOpen. `cur_stage`, `cur_level`: vị trí hiện tại.
- Đếm: `purchases` (tổng số lần nâng cấp), `buy.<Tên>` (cấp của nâng cấp đó, ví dụ `buy.Power`), `draws`, `merges`, `summons`, `stars`, `rebirths`.
- Thời gian: `play_min` (phút chơi tích cực), `day` (từ 1), `session` (phiên trong ngày, từ 1).
- Trạng thái kịch bản: `step.<id>` (bước đã xong), `choice.<id>` (chuỗi lựa chọn, ví dụ `choice.path_choice == 'A'`), `feature.<Tên>` (tính năng đã mở), `flag.<tên>` (cờ do cột `sets` đặt).
- Số liệu simulator: `m.<key>` (số đo của model, ví dụ `m.hard`, `m.top_grade`), `ms.<mốc>` (mốc sim, ví dụ `ms.first_rebirth`).
- Toán tử: `>= <= > < == !=`, `AND OR NOT` (hoặc `and or not`), ngoặc, số, chuỗi trong nháy đơn, `true`, `false`.

## Dùng

```bash
cp $ROOT/templates/onboarding/UnlockRules.csv $ROOT/templates/onboarding/OnboardingFlow.csv $D/steps/11_journey/
python3 $ROOT/scripts/validate.py --table UnlockRules OnboardingFlow
python3 $ROOT/scripts/onboarding_check.py --design $D --profile f2p_active --days 3
```

`onboarding_check.py` kiểm tĩnh (biểu thức sai, biến lạ, id bước không tồn tại, bước không tới được, lựa chọn thiếu nhánh, tính năng trong ContentsOpen thiếu luật) và kiểm động: chạy lại model sim của `$D/steps/10_sim` theo hồ sơ, đi hết mọi nhánh lựa chọn. Lỗi động gồm tính năng không bao giờ mở, mở rồi mà quá 10 phút chơi chưa dùng, model dùng trước khi luật mở, bước kẹt, block quá `max_min`, luật lệch ContentsOpen. Kết quả ghi vào `steps/11_journey/onboarding_check.md` (kèm sơ đồ mermaid của luồng) và `onboarding_check.json`. Lệnh thoát mã 1 khi có ERROR. Thêm `--no-sim` để chỉ kiểm tĩnh.

Bộ mẫu cố ý mở Rebirth ở stage 13 nhưng chỉ chỉ nút Rebirth từ `reached(16)`, lúc lần tái sinh đáng giá. Nếu lệnh kiểm báo Rebirth mở lâu mà chưa dùng, hãy rút ngắn khoảng này trong thiết kế thật: dời mốc mở trong ContentsOpen hoặc cho lần tái sinh đầu lời sớm hơn.
