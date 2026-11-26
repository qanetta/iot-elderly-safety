#pragma once
// Copy file này thành config.h (cùng thư mục) rồi điền. config.h KHÔNG được commit.

#define NODE_ID "W01"

// Lấy mẫu gia tốc cho TinyML
#define SAMPLE_RATE_HZ 50

// 1: chỉ in dữ liệu gia tốc "ax,ay,az" mỗi dòng cho edge-impulse-data-forwarder
// 0: chạy suy luận TinyML và gửi sự kiện qua BLE
#define DATA_FORWARDER_MODE 1

// Ngưỡng tin cậy để báo ngã
#define FALL_CONF_THRESHOLD 0.80f

// ---- Chân trên ESP32-C3 SuperMini (đã xác nhận trên board thật) ----
// Lưu ý: GPIO 8/9 là chân I2C mặc định của SuperMini (mạch GY-521 có sẵn trở kéo lên 3.3 V)
// Tránh GPIO 2 (strapping) và 18, 19 (USB)
#define PIN_I2C_SDA 8            // MPU6050 SDA (mặc định SuperMini)
#define PIN_I2C_SCL 9            // MPU6050 SCL (mặc định SuperMini)
#define PIN_SOS     10           // nút SOS, chân còn lại nối GND (INPUT_PULLUP)
#define PIN_BATTERY 3            // ADC, cầu chia áp 2 x 100 kΩ từ OUT+ của TP4056

// ---- Thời gian ----
#define HEARTBEAT_INTERVAL_MS 10000   // gói trạng thái mỗi 10 s (nhịp tín hiệu)
#define SOS_HOLD_MS           2000    // giữ nút SOS 2 s mới tính, tránh bấm nhầm
