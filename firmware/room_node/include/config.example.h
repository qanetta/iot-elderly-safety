#pragma once
// Copy file này thành config.h (cùng thư mục) rồi điền. config.h KHÔNG được commit.
// Trạm báo động (Room-R01): còi, LED, nút "Tôi ổn", ESP-NOW tới Bridge, webserver (T07).

#define NODE_ID "R01"

// ---- Wi-Fi 2.4 GHz cho webserver (T07) ----
// ESP-NOW và Wi-Fi dùng chung kênh. Trạm thử nối WIFI_SSID (router hoặc hotspot điện thoại,
// hotspot iPhone bật "Tối đa hóa tương thích" để phát 2.4 GHz):
//   - nối được VÀ đúng kênh WIFI_CHANNEL -> web ở IP do Wi-Fi cấp, hoặc http://tram-r01.local
//   - không được hoặc khác kênh -> trạm tự phát Wi-Fi AP_SSID ở kênh WIFI_CHANNEL, web ở http://192.168.4.1
// Để trống WIFI_SSID ("") thì luôn tự phát Wi-Fi.
#define WIFI_SSID     "ten-wifi"
#define WIFI_PASSWORD "mat-khau"
#define WIFI_CHANNEL  6          // phải trùng WIFI_CHANNEL của Bridge

// Wi-Fi trạm tự phát (mặc định ở src/station_defaults.h nếu không khai báo)
#define AP_SSID     "TramBaoDong-R01"
#define AP_PASSWORD "tramr01ok"   // tối thiểu 8 ký tự

// ---- MAC của Bridge: Bridge in ra serial khi khởi động ----
// Ví dụ 24:58:7C:AB:12:34 -> {0x24, 0x58, 0x7C, 0xAB, 0x12, 0x34}
static const uint8_t BRIDGE_MAC[6] = {0x00, 0x00, 0x00, 0x00, 0x00, 0x00};

// ---- Chân ----
#define PIN_BUZZER 17            // D8 -> I/O module buzzer MH-FMD (VCC 3.3 V)
#define PIN_BUTTON 18            // D9 -> nút "Tôi ổn", chân còn lại nối GND (INPUT_PULLUP)
#define PIN_LED    48            // D13, LED có sẵn trên board: sáng khi còi đang "bật"

// ---- Còi ----
#define BUZZER_ACTIVE_LOW 1      // MH-FMD kích mức thấp: ghi LOW là kêu
#define QUIET_MODE        1      // 1: còi im, chỉ LED sáng (thử ở nơi cần yên tĩnh). Quay demo đặt 0

// ---- Thời gian ----
#define DEBOUNCE_MS  40          // chống dội nút
#define HEARTBEAT_MS 10000       // gửi gói trạng thái mỗi 10 s dù không có sự kiện
