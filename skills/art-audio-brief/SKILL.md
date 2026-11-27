---
name: art-audio-brief
description: Viết art bible, danh sách asset, danh sách âm thanh, danh sách màn hình và prompt art cho game Idle RPG để đội art hoặc harness agent tạo. Dùng ở bước 14.
---

# 14 · art-audio-brief: art, âm thanh, màn hình

`$ROOT` = hai cấp trên thư mục file này. `$D` = thư mục thiết kế hiện tại. `$REF` = bộ tham chiếu (`python3 $ROOT/scripts/ref.py path`; trống = không dùng; xem `rules.md` §1).

## Đọc trước

- `$ROOT/references/rules.md` (mục 4: không dùng key asset gốc), `$ROOT/references/studio_defaults.yaml` (`art_style`, `splash`).
- `$D/steps/01_vision/answers.yaml` (`production.art_*`, `production.camera`, `production.audio_style`, `production.languages`), `$D/steps/02_story/world.md`, `characters.csv`, `$D/glossary.yaml`, cột `art_key`, `vfx_hint`, `sfx_hint` trong mọi CSV của `$D/data/`, `$D/steps/03_loop/core_loop.md`, `$D/data/ContentsOpen.csv`.
- Bộ tham chiếu (nếu có): ghi chú `python3 $ROOT/scripts/ref.py note art-audio-brief` và các file ghi chú đó chỉ tới.

## Các bước

1. **Art bible** (`steps/14_art/art_bible.md`): phong cách (`production.art_style`, `production.art_substyle`) và quy cách asset theo phong cách và engine (pixel: kích thước sprite, giới hạn màu, lọc nearest, tỉ lệ phóng số nguyên; 2D: sprite sheet/atlas, độ phân giải gốc; 3D: số poly, kích thước texture, glTF cho web, FBX/prefab cho Unity), bảng màu chính (`production.art_palette`) và màu theo bậc (cột `frame_color` của `Grade.csv`), hình khối, ánh sáng, tỉ lệ nhân vật (`production.art_proportion`), góc camera, quy tắc UI (nút, số lớn, font, độ dài chữ theo `production.languages`), splash theo `production.splash` (logo thật thì không vẽ logo mới).
2. **Asset** (`steps/14_art/AssetList.csv`): gom mọi `art_key` trong `data/` và `steps/02_story/characters.csv`; thêm nền theo vùng (chương), UI, icon tiền tệ, VFX theo `Effect.vfx_hint`. Cột: loại, mô tả đủ để người hoặc harness tạo, dùng ở đâu, ưu tiên (P0 = phase 1).
3. **Âm thanh** (`steps/14_art/AudioList.csv`): nhạc theo vùng và boss, SFX cho mỗi loại đạn và hiệu ứng (`sfx_hint`), UI (mua, rút, gộp, Rebirth), giọng (nếu có), theo `production.audio_style`.
4. **Màn hình** (`steps/14_art/screens.md`): danh sách màn hình và popup (sảnh, nâng cấp, vũ khí, Rebirth, shop, pass, sự kiện, cài đặt, offline), mỗi màn: thành phần, nút nào ẩn cho tới bước FTUE nào (theo `steps/11_journey/FTUE.csv`, và `ui_before` của `UnlockRules.csv` nếu đã có), sơ đồ điều hướng mermaid.
5. **Prompt art**: mỗi nhóm asset một prompt mẫu theo art bible.
6. `python3 $ROOT/scripts/validate.py --table AssetList AudioList`, `python3 $ROOT/scripts/originality_scan.py --path $D/art`, `python3 $ROOT/scripts/studio_state.py done art-audio-brief`.

## Đầu ra

`$D/steps/14_art/art_bible.md`, `AssetList.csv`, `AudioList.csv`, `screens.md`.

## Cổng

Mọi `art_key` trong data có dòng asset; mọi hiệu ứng có dòng âm thanh; không key asset gốc.
