# Quy tắc của bộ tham chiếu

Bộ này là private. Không commit vào repo công khai. Chuẩn: `references/ref_pack_spec.md` của plugin `idle`.

## Thứ tự nguồn

1. Code gốc (hàm tính, hằng): `RE: <file>:<hàm>`.
2. Bảng config gốc: `RE: <bảng>:<cột>:<dòng>`.
3. Log hoặc đo khi chạy game: `RE: log <mô tả>`.
4. Suy ra: `INFERRED: <cách suy>`.

## Nhãn tin cậy

- `[V]` đã kiểm trong code gốc và có ca trong `model/cases.json` khớp.
- `[S]` đọc từ code một lần, chưa có ca kiểm.
- `[D]` lấy từ bảng config gốc.
- `[I]` suy ra; skill dùng số này phải ghi D-entry.

## Ghi chú riêng của game mẫu

TODO: làm tròn, đơn vị, thứ tự tính, chỗ chưa RE được.
