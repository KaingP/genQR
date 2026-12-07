# genQR – Tạo mã QR hàng loạt

## Chạy
**Cách nhanh nhất:** tải [`release/genQR.exe`](release/genQR.exe) rồi bấm đúp – không cần cài gì (Windows 10/11 64-bit).
Lần đầu Windows SmartScreen có thể cảnh báo, bấm **More info → Run anyway**.

**Chạy từ mã nguồn:** bấm đúp **run.bat**. Nếu máy chưa có Python, nó tự tải và cài Python 3.13 (cho user hiện tại, không cần admin),
rồi tự cài `qrcode` và `Pillow` (cần mạng ở lần đầu), sau đó mở ứng dụng.

**Đóng gói lại exe:** bấm đúp **build.bat** → ra file `release\genQR.exe`.

## Dùng
1. Dán mã vào ô bên trái, **mỗi dòng một mã** (hoặc bấm **Mở file** để nạp .txt / .csv – với CSV lấy cột đầu tiên).
2. Bấm **Tạo QR** (hoặc Ctrl+Enter). Dòng trống bị bỏ qua, dòng trùng vẫn giữ.
3. Lưới bên phải hiện 60 mã/trang, có nhãn chữ dưới mỗi mã. Dùng ◀ ▶ để chuyển trang, ô **Tìm** để lọc.
4. **Bấm vào một mã** để phóng to cho dễ quét (Esc để đóng).
5. **Tải tất cả (.zip)**: mỗi mã thành một ảnh PNG có nhãn, tên dạng `0001_ABC123.png`. Có thể bấm **Huỷ** giữa chừng.

**Sửa lỗi** (L/M/Q/H): mức càng cao thì mã càng chịu được bẩn/mờ nhưng chứa được ít chữ hơn. Mặc định M.
Nội dung quá dài để vừa một mã QR sẽ bị bỏ qua và có cảnh báo.

## File
- `app.py` – giao diện
- `core.py` – tạo QR, vẽ nhãn, xuất ZIP
- `run.bat` – chạy từ mã nguồn (tự cài Python + thư viện)
- `build.bat` – đóng gói thành `release/genQR.exe`
- `tests/` – kiểm thử (`python -m pytest tests`, cần thêm `opencv-python`, `numpy`, `pytest`)
