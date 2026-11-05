#include <Arduino.h>
#if __has_include("config.h")
#include "config.h"
#else
#error "Chua co include/config.h: copy include/config.example.h thanh config.h roi dien"
#endif
#include "protocol.h"

// Thiết bị đeo – Người 1
// Việc cần làm (xem sổ tay, bảng tính năng F01–F03):
//  1. Đọc MPU6050 ở SAMPLE_RATE_HZ
//  2. DATA_FORWARDER_MODE = 1: in "ax,ay,az" mỗi dòng cho Edge Impulse
//  3. Chạy model TinyML (thư viện export đặt trong lib/)
//  4. Gửi WearablePacket qua BLE notify, chờ AckPacket, gửi lại nếu chưa có ACK
//  5. Nút SOS: gửi ngay với sos = 1

void setup() {
  Serial.begin(115200);
  delay(1000);
  Serial.printf("# Wearable %s khoi dong, protocol v%d\n", NODE_ID, PROTOCOL_VERSION);
}

void loop() {
  delay(1000);
}
