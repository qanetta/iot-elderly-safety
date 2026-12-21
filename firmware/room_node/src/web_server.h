#pragma once
// Webserver trên trạm báo động (CV22, T07). Dùng WebServer có sẵn của Arduino-ESP32, không thêm thư viện.
//   GET  /             trang web (HTML/CSS/JS nhúng trong firmware, không tải gì từ Internet)
//   GET  /api/state    trạng thái JSON: còi, đèn, Wi-Fi, liên kết ESP-NOW, nhật ký sự kiện
//   POST /api/ok       giống nhấn nút "Tôi ổn": tắt còi + gửi ok_pressed lên Gateway
//   POST /api/buzzer_off  chỉ tắt còi tại chỗ (không hủy cảnh báo trên Gateway)

struct WebActions {
  void (*okPressed)(bool fromWeb);  // xử lý "Tôi ổn" (cùng hàm với nút thật)
  void (*buzzerOffWeb)();
};

void webInit(const WebActions& actions);
void webLoop();  // gọi trong loop()
