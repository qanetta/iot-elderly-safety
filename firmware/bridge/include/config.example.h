#pragma once
// Copy file này thành config.h (cùng thư mục) rồi điền. config.h KHÔNG được commit.

#define NODE_ID "B01"

// Bridge KHÔNG kết nối Wi-Fi, nhưng phải đặt cùng kênh với router mà trạm báo động dùng
#define WIFI_CHANNEL 6

#define SERIAL_BAUD 115200

// MAC của trạm báo động: Bridge học từ gói đầu tiên nhận được, không cần điền tay.
