#pragma once
// Wi-Fi của trạm báo động (CV11). ESP-NOW và Wi-Fi dùng CHUNG một kênh radio, nên:
//   1. Thử nối Wi-Fi WIFI_SSID (router / hotspot điện thoại 2.4 GHz).
//   2. Nối được và đúng kênh WIFI_CHANNEL -> dùng luôn (chế độ "sta").
//   3. Không nối được, hoặc khác kênh -> tự phát Wi-Fi riêng AP_SSID ở kênh WIFI_CHANNEL (chế độ "ap"),
//      web mở ở http://192.168.4.1. Dùng được cả khi không có Internet.
//   4. Đang ở "sta" mà mất Wi-Fi quá STA_LOST_MS -> chuyển sang "ap" (tránh trạm dò kênh làm rớt ESP-NOW).

#include <Arduino.h>

void wifiSetup();          // gọi TRƯỚC espnowInit()
void wifiLoop();           // gọi trong loop()
const char* wifiMode();    // "sta" hoặc "ap"
const char* wifiSsid();    // SSID đang dùng
String wifiIp();           // IP để mở web
int wifiChannel();
int wifiRssi();            // chỉ có nghĩa ở chế độ "sta"
