# genQR – Tạo mã QR hàng loạt

## Chạy
Bấm đúp **run.bat**. Lần đầu nó tự cài 2 thư viện `qrcode` và `Pillow` (cần mạng), sau đó mở ứng dụng.
Máy cần có **Python 3.9+** (https://www.python.org/downloads/ – khi cài nhớ tick "Add python.exe to PATH").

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
- `tests/` – kiểm thử (`python -m pytest tests`, cần thêm `opencv-python`, `numpy`, `pytest`)
