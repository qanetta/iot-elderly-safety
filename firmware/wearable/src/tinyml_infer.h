#pragma once
#include <stdint.h>

// Khung suy luận TinyML trên thiết bị đeo (CV19, T04).
// Khi export thư viện Arduino từ Edge Impulse vào firmware/wearable/lib/,
// đặt #define TINYML_ENABLE 1 và chỉnh tên header ở tinyml_infer.cpp.

#ifndef TINYML_ENABLE
#define TINYML_ENABLE 1
#endif

void tinymlInit();

// Đẩy 1 mẫu gia tốc (đơn vị g, ở 50 Hz) vào bộ đệm cửa sổ.
// Trả về true khi có kết quả suy luận mới (kèm activity, fall_conf và thời gian suy luận µs).
bool tinymlPushSample(float ax,
                      float ay,
                      float az,
                      uint8_t& outActivity,
                      float& outFallConf,
                      uint32_t& outInferUs);
