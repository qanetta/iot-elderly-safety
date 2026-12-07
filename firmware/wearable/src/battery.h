#pragma once
#include <stdint.h>

// Đo điện áp và quy đổi % pin LiPo 3.7 V qua cầu chia áp 2 x 100 kΩ trên GPIO3 (CV30).
void batteryInit();
uint8_t batteryReadPercent(float* outVolts = nullptr);
