#include <Arduino.h>
#if __has_include("config.h")
#include "config.h"
#else
#error "Chua co include/config.h: copy include/config.example.h thanh config.h roi dien"
#endif
#include "protocol.h"
#include <WiFi.h>

// Trạm báo động (Room-R01) – Người 2
// Việc cần làm (xem firmware/room_node/README.md):
//  1. Còi D8, LED D13, nút "Tôi ổn" D9 (nhấn: tắt còi + gửi ok_pressed)        CV23
//  2. Gửi RoomPacket qua ESP-NOW tới BRIDGE_MAC mỗi HEARTBEAT_MS, có seq       CV10, CV20
//  3. Nhận CommandPacket (setBuzzer, setLight), trả AckPacket                  CV23, CV24
//  4. Wi-Fi + ESP-NOW cùng WIFI_CHANNEL; webserver trong LAN (T07)             CV11, CV22
//  temp, hum, motion, door trong RoomPacket tạm gửi 0 (mở rộng F04)

void setup() {
  Serial.begin(115200);
  delay(1000);
  WiFi.mode(WIFI_STA);
  Serial.printf("# Tram bao dong %s khoi dong, protocol v%d\n", NODE_ID, PROTOCOL_VERSION);
  Serial.printf("# MAC: %s\n", WiFi.macAddress().c_str());
}

void loop() {
  delay(1000);
}
