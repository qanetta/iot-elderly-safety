#pragma once
// Nhật ký sự kiện trên trạm (lưu trong RAM, mất khi khởi động lại), hiển thị trên web (F06).
// Thời gian tính bằng millis() vì trạm không cần biết giờ thật; web đổi ra "x phút trước".

#include <stdint.h>

enum EventKind : uint8_t {
  EV_BOOT,
  EV_OK_BUTTON,      // nhấn nút "Tôi ổn" trên trạm
  EV_OK_WEB,         // bấm "Tôi ổn" trên web
  EV_BUZZER_OFF_WEB, // bấm "Tắt còi" trên web
  EV_BUZZER_ON_CMD,  // lệnh setBuzzer(true) từ Gateway
  EV_BUZZER_OFF_CMD,
  EV_LIGHT_ON_CMD,
  EV_LIGHT_OFF_CMD,
};

struct EventEntry {
  uint32_t ms;
  EventKind kind;
};

constexpr int EVENT_LOG_SIZE = 30;

void eventAdd(EventKind kind);
int eventCount();                          // số sự kiện đang lưu (tối đa EVENT_LOG_SIZE)
const EventEntry& eventAt(int i);          // i = 0 là mới nhất
const char* eventText(EventKind kind);     // mô tả không dấu (dùng cho Serial); web tự dịch theo mã
const char* eventCode(EventKind kind);     // mã ngắn cho JSON
