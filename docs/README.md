# Tài liệu

## Minh chứng (`evidence/`)

Mỗi mã điểm một thư mục. Tên file: `YYYYMMDD_<mô-tả-ngắn>.<đuôi>`, ví dụ `20261116_espnow-seq-hai-dau.log`.
Tính năng chạy được lần đầu là lưu ngay. Video để trên Drive chung, ghi link vào `evidence/links.md`.

| Mã | Minh chứng tối thiểu |
| --- | --- |
| T03 | Log BLE hai đầu; ảnh thiết bị đeo |
| T04 | Log kết quả và thời gian suy luận; video ngã -> nhận đúng |
| T05 | Ảnh Edge Impulse: dữ liệu, model, ma trận nhầm lẫn, export |
| T06 | Log có `seq` hai đầu (lệnh còi xuống, `ok_pressed` lên) |
| T07 | Ảnh web trên trạm báo động; video tắt còi khi mất Internet |
| T08 | Log Gateway; ảnh thiết bị con trên CoreIOT; video lệnh xuống node |
| T09 | Ảnh khung hình YOLO-pose phát hiện ngã; telemetry `cam_fall`; kết quả đo FPS |
| T10 | Ảnh trang Giám sát có nhật ký và snapshot |
| T11 | Ảnh device profile, dashboard; video điều khiển từ xa |
| T12 | Ảnh sơ đồ RuleChain; log qua từng tầng |
| T13 | Ảnh notification trên điện thoại: cảnh báo ngã, pin dưới 20 %, mất tín hiệu thiết bị đeo |
| T15 | Ảnh `Gateway-Home` với thiết bị con và tab Relations; trạng thái kết nối/mất kết nối; video đổi `alert_wait_ok_sec` trên CoreIOT -> log Gateway áp dụng |
| N06 | Ảnh trang Sự kiện (lịch sử, bộ lọc); một clip sự kiện đã ghi; video phát hiện -> tự ghi -> xem lại |
| N02 | Video có tiếng loa hỏi thăm và bấm nút trả lời |
| N04 | Bảng và ảnh so sánh tốc độ YOLO-pose chạy CPU vs GPU (`benchmark_results.csv`, ảnh benchmark/Task Manager GPU) |

## Hình ảnh (`images/`)

Sơ đồ kiến trúc, đấu nối, ảnh phần cứng dùng trong báo cáo.
