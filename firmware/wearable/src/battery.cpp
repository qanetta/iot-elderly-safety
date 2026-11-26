#include "battery.h"

#include <Arduino.h>

#if __has_include("config.h")
#include "config.h"
#endif

#ifndef PIN_BATTERY
#define PIN_BATTERY 3
#endif
#ifndef BATTERY_DIVIDER_RATIO
// Cầu chia áp 2 điện trở 100 kΩ bằng nhau: Vbat = Vadc * 2
#define BATTERY_DIVIDER_RATIO 2.0f
#endif

namespace {
constexpr int ADC_SAMPLES = 16;

struct VoltagePoint {
  float volts;
  uint8_t pct;
};

// Đường cong xả đặc trưng cho cell LiPo 3.7 V ở tải nhẹ
constexpr VoltagePoint LIPO_CURVE[] = {
    {4.20f, 100},
    {4.05f, 85},
    {3.90f, 65},
    {3.78f, 40},
    {3.68f, 20},
    {3.55f, 10},
    {3.30f, 0},
};

uint8_t voltageToPercent(float v) {
  if (v >= LIPO_CURVE[0].volts) {
    return 100;
  }
  const size_t n = sizeof(LIPO_CURVE) / sizeof(LIPO_CURVE[0]);
  if (v <= LIPO_CURVE[n - 1].volts) {
    return 0;
  }
  for (size_t i = 0; i < n - 1; ++i) {
    const float vHi = LIPO_CURVE[i].volts;
    const float vLo = LIPO_CURVE[i + 1].volts;
    if (v <= vHi && v >= vLo) {
      const float ratio = (v - vLo) / (vHi - vLo);
      const float pct = LIPO_CURVE[i + 1].pct + ratio * (LIPO_CURVE[i].pct - LIPO_CURVE[i + 1].pct);
      return static_cast<uint8_t>(pct + 0.5f);
    }
  }
  return 0;
}
}  // namespace

void batteryInit() {
  analogReadResolution(12);
  analogSetPinAttenuation(PIN_BATTERY, ADC_11db);
}

uint8_t batteryReadPercent(float* outVolts) {
  uint32_t sumMv = 0;
  for (int i = 0; i < ADC_SAMPLES; ++i) {
    sumMv += analogReadMilliVolts(PIN_BATTERY);
  }
  const float adcVolts = (static_cast<float>(sumMv) / ADC_SAMPLES) / 1000.0f;
  const float batVolts = adcVolts * BATTERY_DIVIDER_RATIO;
  if (outVolts != nullptr) {
    *outVolts = batVolts;
  }
  return voltageToPercent(batVolts);
}
