#pragma once
// Giá trị mặc định cho các cấu hình mới thêm, để config.h cũ (chưa có các dòng này) vẫn build được.
// Muốn đổi thì #define trong include/config.h.

#include "config.h"

#ifndef AP_SSID
#define AP_SSID "TramBaoDong-R01"     // Wi-Fi riêng trạm tự phát khi không dùng được WIFI_SSID
#endif
#ifndef AP_PASSWORD
#define AP_PASSWORD "tramr01ok"       // tối thiểu 8 ký tự
#endif
#ifndef MDNS_NAME
#define MDNS_NAME "tram-r01"          // ở chế độ sta: mở http://tram-r01.local
#endif
#ifndef WIFI_CONNECT_TIMEOUT_MS
#define WIFI_CONNECT_TIMEOUT_MS 10000 // chờ nối WIFI_SSID lúc khởi động
#endif
#ifndef STA_LOST_MS
#define STA_LOST_MS 30000             // mất Wi-Fi lâu hơn thì chuyển sang tự phát Wi-Fi
#endif
