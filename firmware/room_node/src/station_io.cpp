#include "station_io.h"

#include <Arduino.h>

#include "config.h"

namespace {
bool g_buzzerOn = false;
bool g_lightOn = false;

// LED sáng khi còi đang bật hoặc khi có lệnh bật đèn
void updateLed() {
  digitalWrite(PIN_LED, (g_buzzerOn || g_lightOn) ? HIGH : LOW);
}

void writeBuzzerPin(bool sound) {
  // Module MH-FMD kích mức thấp: muốn kêu thì ghi LOW
  const bool level = BUZZER_ACTIVE_LOW ? !sound : sound;
  digitalWrite(PIN_BUZZER, level ? HIGH : LOW);
}
}  // namespace

void ioInit() {
  writeBuzzerPin(false);  // ghi mức "tắt" TRƯỚC khi đặt OUTPUT
  pinMode(PIN_BUZZER, OUTPUT);
  pinMode(PIN_BUTTON, INPUT_PULLUP);
  pinMode(PIN_LED, OUTPUT);
  updateLed();
}

void ioSetBuzzer(bool on) {
  g_buzzerOn = on;
  writeBuzzerPin(on && !QUIET_MODE);
  updateLed();
  Serial.printf("# coi = %s%s\n", on ? "BAT" : "TAT", (on && QUIET_MODE) ? " (QUIET_MODE: chi LED)" : "");
}

void ioSetLight(bool on) {
  g_lightOn = on;
  updateLed();
  Serial.printf("# den = %s\n", on ? "BAT" : "TAT");
}

bool ioBuzzerOn() { return g_buzzerOn; }
bool ioLightOn() { return g_lightOn; }

bool ioButtonPressed() {
  static int stableState = HIGH;
  static int lastReading = HIGH;
  static uint32_t lastChange = 0;

  const int reading = digitalRead(PIN_BUTTON);
  if (reading != lastReading) {
    lastChange = millis();
    lastReading = reading;
  }
  if (millis() - lastChange > DEBOUNCE_MS && reading != stableState) {
    stableState = reading;
    if (stableState == LOW) return true;  // INPUT_PULLUP: LOW là đang nhấn
  }
  return false;
}
