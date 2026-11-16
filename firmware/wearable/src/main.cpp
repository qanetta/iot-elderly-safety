#include <Arduino.h>
#if __has_include("config.h")
#include "config.h"
#else
#error "Chua co include/config.h: copy include/config.example.h thanh config.h roi dien"
#endif
#include "protocol.h"

// Thiết bị đeo (Wearable-W01, ESP32-C3 SuperMini) – Người 1
// Việc cần làm (xem firmware/wearable/README.md, tính năng F01–F03):
//  1. Đọc MPU6050 ở SAMPLE_RATE_HZ (Wire.begin(PIN_I2C_SDA, PIN_I2C_SCL))       CV16
//  2. DATA_FORWARDER_MODE = 1: in "ax,ay,az" mỗi dòng cho Edge Impulse            CV16
//  3. Chạy model TinyML (thư viện export đặt trong lib/)                          CV19
//  4. Gửi WearablePacket qua BLE notify mỗi HEARTBEAT_INTERVAL_MS và ngay khi ngã,
//     chờ AckPacket, gửi lại nếu chưa có ACK                                       CV30
//  5. Nút SOS giữ SOS_HOLD_MS: gửi ngay với sos = 1                               CV30
//  6. Đo % pin qua PIN_BATTERY, gửi trong trường battery                          CV30

void setup() {
  Serial.begin(115200);
  delay(1000);
  Serial.printf("# Wearable %s khoi dong, protocol v%d\n", NODE_ID, PROTOCOL_VERSION);
}

void loop() {
  delay(1000);
}
