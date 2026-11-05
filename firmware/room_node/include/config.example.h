#pragma once
// Copy file này thành config.h (cùng thư mục) rồi điền. config.h KHÔNG được commit.

#define NODE_ID "R01"

// Wi-Fi 2.4 GHz cho webserver local (T07)
#define WIFI_SSID     "ten-wifi"
#define WIFI_PASSWORD "mat-khau"

// MAC của Bridge – Bridge in ra serial khi khởi động
static const uint8_t BRIDGE_MAC[6] = {0x00, 0x00, 0x00, 0x00, 0x00, 0x00};

#define TELEMETRY_INTERVAL_MS 10000

// TODO (Người 2): chân PIR, công tắc cửa, còi, LED, nút "Tôi ổn", I2C cảm biến nhiệt ẩm
