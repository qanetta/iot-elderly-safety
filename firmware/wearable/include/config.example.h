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

// TODO (Người 1): chân I2C của MPU6050, chân nút SOS, chân đo pin
