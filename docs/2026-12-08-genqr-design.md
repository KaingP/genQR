# genQR – Thiết kế (bản ngắn)

Ngày: 2026-12-08

## Mục đích
Ứng dụng trên máy tính để nhập số lượng lớn chữ/mã (mỗi dòng một mã), tạo mã QR cho từng mã và xem ngay trên màn hình để quét bằng điện thoại. Chỉ người dùng tự dùng để quét, không in ấn.

## Mục tiêu
- Dán/nhập nhiều dòng (hàng trăm đến vài nghìn), hoặc mở file .txt/.csv.
- Tạo QR cho mỗi dòng, hiển thị dạng lưới, **nhãn chữ dưới mỗi mã**.
- Bấm vào một mã để phóng to (dễ quét).
- Nút **Tải tất cả**: xuất một file .zip, mỗi mã là một ảnh PNG có nhãn chữ bên dưới.
- Hỗ trợ tiếng Việt có dấu (cả trong QR lẫn nhãn).

## Không làm
- In ấn hàng loạt / bố cục trang in.
- Lưu lịch sử, cơ sở dữ liệu, đăng nhập.
- Đóng gói thành file .exe (có thể làm sau nếu cần).

## Thất bại nếu
- Ứng dụng treo/đơ khi dán vài nghìn mã.
- QR quét ra sai nội dung hoặc mất dấu tiếng Việt.

## Ràng buộc
- Máy Windows, thư mục `E:\genQR`.
- Cần có Python 3 trên máy (giả định; nếu chưa có, `run.bat` sẽ báo hướng dẫn cài).

## Các cách đã cân nhắc
- A. File HTML chạy offline – mở bằng trình duyệt, không cần cài gì.
- B. File HTML dùng thư viện từ internet – cần mạng.
- **C. Ứng dụng Python có cửa sổ riêng – NGƯỜI DÙNG CHỌN.** Đổi lại cần cài Python + 2 thư viện.

## Cách làm (quyết định của Claude, người dùng có thể sửa)
- Python 3 + **Tkinter** (có sẵn trong Python) cho giao diện; **qrcode** + **Pillow** để tạo ảnh QR và vẽ nhãn; **zipfile** (có sẵn) để đóng gói.
- Bố cục cửa sổ: bên trái ô nhập nhiều dòng + nút Mở file / Tạo QR / Xoá; bên phải lưới QR có thanh cuộn, ô tìm kiếm, phân trang; nút Tải tất cả (.zip).
- Bỏ qua dòng trống, giữ nguyên dòng trùng (có thể báo số dòng trùng).
- Chống đơ: chỉ vẽ QR của trang đang xem (vd. 60 mã/trang); xuất ZIP chạy nền với thanh tiến trình.
- Phóng to: bấm vào mã mở cửa sổ hiển thị QR cỡ lớn + nhãn.
- Nhãn dùng font Arial của Windows (có dấu tiếng Việt), tự xuống dòng nếu dài.
- Tên ảnh trong ZIP: số thứ tự + mã (lọc bỏ ký tự không hợp lệ trong tên file), vd. `0001_ABC123.png`.
- File: `genqr.py`, `requirements.txt`, `run.bat` (tự cài thư viện lần đầu rồi chạy), `README.md`.

## Để người xây dựng tự quyết
Màu sắc, kích thước mặc định của QR, số mã mỗi trang, mức sửa lỗi QR mặc định (M).
