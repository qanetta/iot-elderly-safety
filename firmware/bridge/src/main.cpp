#include <Arduino.h>
#if __has_include("config.h")
#include "config.h"
#else
#error "Chua co include/config.h: copy include/config.example.h thanh config.h roi dien"
#endif
#include "protocol.h"
#include <WiFi.h>

// Bridge – Người 2
// Việc cần làm (xem sổ tay, mục Quy ước kỹ thuật):
//  1. Nhận ESP-NOW từ Node phòng (cùng WIFI_CHANNEL)
//  2. Nhận BLE notify từ thiết bị đeo, gửi lại AckPacket
//  3. In mỗi gói thành MỘT DÒNG JSON trên Serial; dòng log gỡ lỗi bắt đầu bằng '#'
//  4. Đọc lệnh JSON từ Serial {"to":"R01","method":"setBuzzer","params":false}
//     rồi gửi CommandPacket qua ESP-NOW

void setup() {
  Serial.begin(SERIAL_BAUD);
  delay(1000);
  WiFi.mode(WIFI_STA);
  Serial.printf("# Bridge %s khoi dong, protocol v%d\n", NODE_ID, PROTOCOL_VERSION);
  Serial.printf("# MAC cua Bridge (dien vao BRIDGE_MAC cua node): %s\n", WiFi.macAddress().c_str());
}

void loop() {
  delay(1000);
}
