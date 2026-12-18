#include "tinyml_infer.h"

#include <Arduino.h>
#include <cstring>

#include "protocol.h"

#if TINYML_ENABLE
// Sau khi export thư viện từ Edge Impulse (CV18) vào firmware/wearable/lib/,
// sửa dòng include dưới đây đúng theo tên project Edge Impulse của nhóm.
#include <wearable-fall_inferencing.h>
#endif

namespace {
#if TINYML_ENABLE
float g_features[EI_CLASSIFIER_DSP_INPUT_FRAME_SIZE] = {0};
size_t g_featIdx = 0;

uint8_t mapLabelToActivity(const char* label) {
  if (std::strcmp(label, "fall") == 0) return ACT_FALL;
  if (std::strcmp(label, "sit") == 0) return ACT_SIT;
  if (std::strcmp(label, "lie") == 0) return ACT_LIE;
  return ACT_WALK;
}
#endif
}  // namespace

void tinymlInit() {
#if TINYML_ENABLE
  g_featIdx = 0;
  run_classifier_init();
  Serial.printf("# [TinyML] San sang (window=%d mau, %d truc)\n",
                EI_CLASSIFIER_RAW_SAMPLE_COUNT,
                EI_CLASSIFIER_RAW_SAMPLES_PER_FRAME);
#else
  Serial.println("# [TinyML] Chua bat model (TINYML_ENABLE=0), cho export thu vien Edge Impulse (CV19)");
#endif
}

bool tinymlPushSample(float ax,
                      float ay,
                      float az,
                      uint8_t& outActivity,
                      float& outFallConf,
                      uint32_t& outInferUs) {
#if TINYML_ENABLE
  if (g_featIdx + 3 <= EI_CLASSIFIER_DSP_INPUT_FRAME_SIZE) {
    g_features[g_featIdx++] = ax;
    g_features[g_featIdx++] = ay;
    g_features[g_featIdx++] = az;
  }

  if (g_featIdx < EI_CLASSIFIER_DSP_INPUT_FRAME_SIZE) {
    return false;
  }

  signal_t signal;
  if (numpy::signal_from_buffer(g_features, EI_CLASSIFIER_DSP_INPUT_FRAME_SIZE, &signal) != 0) {
    g_featIdx = 0;
    return false;
  }

  ei_impulse_result_t result = {0};
  const uint32_t t0 = micros();
  const EI_IMPULSE_ERROR err = run_classifier(&signal, &result, false);
  outInferUs = micros() - t0;

  // Trượt cửa sổ 50% để phản hồi nhanh hơn
  const size_t half = (EI_CLASSIFIER_DSP_INPUT_FRAME_SIZE / 2 / 3) * 3;
  std::memmove(g_features, g_features + half, (EI_CLASSIFIER_DSP_INPUT_FRAME_SIZE - half) * sizeof(float));
  g_featIdx = EI_CLASSIFIER_DSP_INPUT_FRAME_SIZE - half;

  if (err != EI_IMPULSE_OK) {
    Serial.printf("# [TinyML] Loi run_classifier (%d)\n", err);
    return false;
  }

  float bestVal = -1.0f;
  const char* bestLabel = "walk";
  float fallScore = 0.0f;
  for (size_t i = 0; i < EI_CLASSIFIER_LABEL_COUNT; ++i) {
    const char* lbl = result.classification[i].label;
    const float val = result.classification[i].value;
    if (std::strcmp(lbl, "fall") == 0) {
      fallScore = val;
    }
    if (val > bestVal) {
      bestVal = val;
      bestLabel = lbl;
    }
  }

  outActivity = mapLabelToActivity(bestLabel);
  outFallConf = fallScore;
  return true;
#else
  (void)ax;
  (void)ay;
  (void)az;
  outActivity = ACT_WALK;
  outFallConf = 0.0f;
  outInferUs = 0;
  return false;
#endif
}
