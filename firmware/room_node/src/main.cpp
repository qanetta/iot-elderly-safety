#include <Arduino.h>
#if __has_include("config.h")
#include "config.h"
#else
#error "Chua co include/config.h: copy include/config.example.h thanh config.h roi dien"
#endif
#include "protocol.h"
#include <WiFi.h>

// Node phòng – Người 2
// Việc cần làm (xem sổ tay, bảng tính năng F04–F06):
//  1. Đọc nhiệt ẩm mỗi TELEMETRY_INTERVAL_MS; PIR, công tắc cửa, nút "Tôi ổn" theo sự kiện
//  2. Gửi RoomPacket qua ESP-NOW tới BRIDGE_MAC
//  3. Nhận CommandPacket: setBuzzer, setLight
//  4. Webserver local (T07): xem số liệu, tắt còi khi mất Internet

void setup() {
  Serial.begin(115200);
  delay(1000);
  WiFi.mode(WIFI_STA);
  Serial.printf("# Room node %s khoi dong, protocol v%d\n", NODE_ID, PROTOCOL_VERSION);
  Serial.printf("# MAC: %s\n", WiFi.macAddress().c_str());
}

void loop() {
  delay(1000);
}
