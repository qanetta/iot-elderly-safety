#pragma once
// Copy file này thành config.h (cùng thư mục) rồi điền. config.h KHÔNG được commit.

#define NODE_ID "W01"

// Lấy mẫu gia tốc cho TinyML
#define SAMPLE_RATE_HZ 50

// 1: chỉ in dữ liệu gia tốc "ax,ay,az" mỗi dòng cho edge-impulse-data-forwarder / collect_serial.py
// 0: chạy suy luận TinyML và gửi sự kiện qua BLE
#define DATA_FORWARDER_MODE 1

// 1: bật thu dữ liệu không dây 50 Hz qua Wi-Fi (chạy bằng pin, bỏ qua BLE/TinyML)
// 0: dùng chế độ DATA_FORWARDER_MODE / BLE_INFER bình thường
#define WIFI_COLLECT_MODE 0
#define WIFI_AP_MODE      1                 // 1: ESP32 tự phát Wi-Fi 192.168.4.1 (TCP); 0: nối router/hotspot gửi UDP
#define WIFI_AP_SSID      "W01-COLLECT"
#define WIFI_AP_PASSWORD  "12345678"
#define WIFI_SSID         "YOUR_WIFI_SSID"
#define WIFI_PASSWORD     "YOUR_WIFI_PASSWORD"
#define UDP_TARGET_HOST   "192.168.1.100"
#define UDP_TARGET_PORT   5555

// Ngưỡng tin cậy để báo ngã
#define FALL_CONF_THRESHOLD 0.80f

#define PIN_I2C_SDA 8            // MPU6050 SDA 
#define PIN_I2C_SCL 9            // MPU6050 SCL
#define PIN_SOS     10           // nút SOS, chân còn lại nối GND (INPUT_PULLUP)
#define PIN_BATTERY 3            // ADC, cầu chia áp 2 x 100 kΩ từ OUT+ của TP4056

// ---- Thời gian ----
#define HEARTBEAT_INTERVAL_MS 10000   // gói trạng thái mỗi 10 s (nhịp tín hiệu)
#define SOS_HOLD_MS           2000    // giữ nút SOS 2 s mới tính, tránh bấm nhầm
