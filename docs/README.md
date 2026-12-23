# Tài liệu

## Minh chứng (`evidence/`)

Mỗi mã điểm một thư mục. Quy ước tên file: `YYYYMMDD_<mô-tả-ngắn>.<đuôi>`, ví dụ `20261220_bridge_log.log`.
Video dung lượng lớn lưu trên Google Drive chung và ghi link vào [evidence/links.md](evidence/links.md).

| Mã | Minh chứng đã lưu |
| --- | --- |
| T03 | Log và ảnh BLE hai đầu, bảng đo mất gói BLE (`1 m`), ảnh phần cứng thiết bị đeo |
| T04 | Ảnh log suy luận TinyML trên thiết bị, log đo 40 lần thực tế; video demo trên Drive |
| T05 | Ảnh Edge Impulse: dữ liệu `50 Hz`, dataset, ma trận nhầm lẫn, kết quả test `int8`, export Arduino; video thu dữ liệu trên Drive |
| T06 | Log hai đầu có `seq` (lệnh còi/đèn xuống, `ok_pressed` lên) và ảnh đối chiếu Bridge – trạm |
| T07 | Ảnh web trên trạm báo động (cả chế độ tự phát Wi-Fi offline); video tắt còi khi mất Internet trên Drive |
| T08 | Ảnh thiết bị con trên CoreIOT, log/ảnh terminal Gateway, ảnh gửi bù SQLite khi có mạng lại; video trên Drive |
| T09 | Ảnh khung hình YOLO-pose phát hiện ngã (đã làm mờ mặt), kết quả đo FPS; thư mục 5 video kiểm thử trên Drive |
| T10 | Ảnh trang Giám sát có luồng camera làm mờ mặt, cảnh báo theo mức và nhật ký sự kiện |
| T11 | Ảnh device profile (`Wearable`, `Room`), dashboard CoreIOT; video trong `links.md` |
| T12 | Ảnh sơ đồ RuleChain (`wearable`, `room`); video leo thang qua từng tầng trên Drive |
| T13 | Ảnh notification trên điện thoại: cảnh báo ngã, pin dưới 20 %, mất tín hiệu thiết bị đeo |
| T15 | Ảnh `Gateway-Home` với thiết bị con, tab `Relations`, trạng thái mất kết nối và shared attributes; video đổi `alert_wait_ok_sec` trên CoreIOT |
| N04 | Bảng và ảnh so sánh tốc độ YOLO-pose chạy CPU vs GPU (`benchmark_results.csv`, ảnh benchmark) |

> Các thư mục `N02/` (giọng nói – âm thanh) và `N06/` (trang Sự kiện ghi clip) là hạng mục mở rộng chưa thực hiện nên để trống.

## Hình ảnh (`images/`)

Thư mục dự phòng cho sơ đồ kiến trúc, đấu nối và hình dùng trong báo cáo. Hiện ảnh phần cứng được lưu tại `evidence/T03/` và các sơ đồ được chèn trực tiếp trong báo cáo cuối kỳ (`.docx`/`.pdf`).
