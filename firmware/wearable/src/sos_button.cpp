#include "sos_button.h"

#include <Arduino.h>

#if __has_include("config.h")
#include "config.h"
#endif

#ifndef PIN_SOS
#define PIN_SOS 10
#endif
#ifndef SOS_HOLD_MS
#define SOS_HOLD_MS 2000
#endif

namespace {
constexpr uint32_t DEBOUNCE_MS = 50;

bool g_pressed = false;
bool g_triggered = false;
uint32_t g_lastChangeMs = 0;
uint32_t g_pressStartMs = 0;
bool g_lastRaw = HIGH;
}  // namespace

void sosButtonInit() {
  pinMode(PIN_SOS, INPUT_PULLUP);
  g_lastRaw = digitalRead(PIN_SOS);
  g_pressed = (g_lastRaw == LOW);
  g_triggered = false;
  g_lastChangeMs = millis();
  g_pressStartMs = g_lastChangeMs;
}

bool sosButtonPoll() {
  const uint32_t now = millis();
  const bool raw = digitalRead(PIN_SOS);

  if (raw != g_lastRaw) {
    g_lastRaw = raw;
    g_lastChangeMs = now;
  }

  // Chờ ổn định qua thời gian chống dội phím
  if (now - g_lastChangeMs < DEBOUNCE_MS) {
    return false;
  }

  const bool isDown = (raw == LOW);
  if (isDown && !g_pressed) {
    g_pressed = true;
    g_triggered = false;
    g_pressStartMs = now;
  } else if (!isDown && g_pressed) {
    g_pressed = false;
    g_triggered = false;
  }

  if (g_pressed && !g_triggered && (now - g_pressStartMs >= SOS_HOLD_MS)) {
    g_triggered = true;
    return true;
  }
  return false;
}
