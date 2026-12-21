#include "event_log.h"

#include <Arduino.h>

namespace {
EventEntry g_log[EVENT_LOG_SIZE];
int g_next = 0;   // vị trí ghi tiếp theo (vòng tròn)
int g_count = 0;
}  // namespace

void eventAdd(EventKind kind) {
  g_log[g_next] = {millis(), kind};
  g_next = (g_next + 1) % EVENT_LOG_SIZE;
  if (g_count < EVENT_LOG_SIZE) g_count++;
}

int eventCount() { return g_count; }

const EventEntry& eventAt(int i) {
  const int idx = (g_next - 1 - i + EVENT_LOG_SIZE * 2) % EVENT_LOG_SIZE;
  return g_log[idx];
}

const char* eventCode(EventKind kind) {
  switch (kind) {
    case EV_BOOT: return "boot";
    case EV_OK_BUTTON: return "ok_button";
    case EV_OK_WEB: return "ok_web";
    case EV_BUZZER_OFF_WEB: return "buzzer_off_web";
    case EV_BUZZER_ON_CMD: return "buzzer_on_cmd";
    case EV_BUZZER_OFF_CMD: return "buzzer_off_cmd";
    case EV_LIGHT_ON_CMD: return "light_on_cmd";
    case EV_LIGHT_OFF_CMD: return "light_off_cmd";
  }
  return "?";
}

const char* eventText(EventKind kind) {
  switch (kind) {
    case EV_BOOT: return "tram khoi dong";
    case EV_OK_BUTTON: return "nhan nut Toi on";
    case EV_OK_WEB: return "bam Toi on tren web";
    case EV_BUZZER_OFF_WEB: return "tat coi tren web";
    case EV_BUZZER_ON_CMD: return "lenh bat coi";
    case EV_BUZZER_OFF_CMD: return "lenh tat coi";
    case EV_LIGHT_ON_CMD: return "lenh bat den";
    case EV_LIGHT_OFF_CMD: return "lenh tat den";
  }
  return "?";
}
