#include <Arduino.h>
#if __has_include("config.h")
#include "config.h"
#else
#error "Chua co include/config.h: copy include/config.example.h thanh config.h roi dien"
#endif
#include "protocol.h"

#include "battery.h"
#include "ble_link.h"
#include "imu.h"
#include "sos_button.h"
#include "tinyml_infer.h"

// Thiết bị đeo (Wearable-W01, ESP32-C3 SuperMini) – Người 1 (CV16, CV19, CV30)

namespace {
constexpr uint32_t SAMPLE_PERIOD_US = 1000000UL / SAMPLE_RATE_HZ;
constexpr uint32_t FALL_COOLDOWN_MS = 3000;
constexpr uint8_t HEARTBEAT_MAX_RETRIES = 3;
constexpr uint8_t ALERT_MAX_RETRIES = 10;

uint32_t g_lastSampleUs = 0;
uint32_t g_lastHeartbeatMs = 0;
uint32_t g_lastFallAlertMs = 0;
uint32_t g_lastImuWarnMs = 0;

uint8_t g_currentActivity = ACT_WALK;
float g_lastFallConf = 0.0f;
bool g_streamRaw = false;

// Bộ đệm đọc lệnh thử nghiệm qua Serial khi DATA_FORWARDER_MODE == 0
String g_serialCmdBuf;

void handleSerialCommand(const String& cmd) {
  if (cmd == "help") {
    Serial.println("# Lenh thu nghiem: status | stream | fall | sos | walk");
    return;
  }
  if (cmd == "stream") {
    g_streamRaw = !g_streamRaw;
    Serial.printf("# [STREAM] %s xuat ax,ay,az 50Hz qua Serial\n", g_streamRaw ? "BAT" : "TAT");
    return;
  }
  if (cmd == "status") {
    float vbat = 0.0f;
    const uint8_t pct = batteryReadPercent(&vbat);
    float ax = 0.0f;
    float ay = 0.0f;
    float az = 0.0f;
    const bool hasAcc = imuReadAccelG(ax, ay, az);
    const char* sosPinState = (digitalRead(PIN_SOS) == LOW) ? "DOWN" : "UP";
    Serial.printf("# [STATUS] imu=%s", imuIsReady() ? "OK" : "OFF");
    if (hasAcc) {
      Serial.printf(" acc=(%.3f,%.3f,%.3f)g", ax, ay, az);
    }
    Serial.printf(" ble=%s bat=%u%% (%.2fV) sos_btn=%s act=%u\n",
                  bleIsConnected() ? "CONNECTED" : "ADV",
                  pct,
                  vbat,
                  sosPinState,
                  g_currentActivity);
    return;
  }
  if (cmd == "sos") {
    const uint8_t pct = batteryReadPercent();
    Serial.println("# [TEST] Gia lap nhan giu nut SOS -> gui BLE");
    bleSendEvent(g_currentActivity, 0, g_lastFallConf, pct, 1, ALERT_MAX_RETRIES);
    return;
  }
  if (cmd == "fall") {
    const uint8_t pct = batteryReadPercent();
    g_currentActivity = ACT_FALL;
    g_lastFallConf = 0.95f;
    Serial.println("# [TEST] Gia lap phat hien nga -> gui BLE");
    bleSendEvent(ACT_FALL, 1, g_lastFallConf, pct, 0, ALERT_MAX_RETRIES);
    return;
  }
  if (cmd == "walk") {
    const uint8_t pct = batteryReadPercent();
    g_currentActivity = ACT_WALK;
    g_lastFallConf = 0.05f;
    Serial.println("# [TEST] Gia lap trang thai walk -> gui BLE");
    bleSendEvent(ACT_WALK, 0, g_lastFallConf, pct, 0, HEARTBEAT_MAX_RETRIES);
    return;
  }
  Serial.printf("# Lenh khong hop le '%s' (go 'help' de xem)\n", cmd.c_str());
}

void pollSerialCommands() {
  while (Serial.available() > 0) {
    const char c = static_cast<char>(Serial.read());
    if (c == '\r') {
      continue;
    }
    if (c == '\n') {
      g_serialCmdBuf.trim();
      if (g_serialCmdBuf.length() > 0) {
        handleSerialCommand(g_serialCmdBuf);
      }
      g_serialCmdBuf = "";
    } else if (g_serialCmdBuf.length() < 64) {
      g_serialCmdBuf += c;
    }
  }
}
}  // namespace

void setup() {
  Serial.begin(115200);
  // Chờ USB CDC sẵn sàng tối đa 4 s để không mất log khởi động (vẫn tự chạy tiếp khi dùng pin)
  while (!Serial && millis() < 4000) {
    delay(50);
  }
  delay(200);
  Serial.printf("# Wearable %s khoi dong, protocol v%d, mode=%s\n",
                NODE_ID,
                PROTOCOL_VERSION,
                DATA_FORWARDER_MODE ? "DATA_FORWARDER" : "BLE_INFER");

  imuInit();

#if !DATA_FORWARDER_MODE
  sosButtonInit();
  batteryInit();
  tinymlInit();
  bleInit();
  Serial.println("# Go 'help' trong Serial Monitor de test BLE truoc khi dau du cam bien");
#endif

  g_lastSampleUs = micros();
  g_lastHeartbeatMs = millis();
  g_lastImuWarnMs = millis();
}

void loop() {
  const uint32_t nowUs = micros();
  const uint32_t nowMs = millis();

#if DATA_FORWARDER_MODE
  // Chế độ thu dữ liệu 50 Hz cho Edge Impulse (ax,ay,az theo đơn vị g)
  if (static_cast<uint32_t>(nowUs - g_lastSampleUs) >= SAMPLE_PERIOD_US) {
    g_lastSampleUs += SAMPLE_PERIOD_US;
    // Bắt kịp nếu bị trễ quá nhiều chu kỳ
    if (static_cast<uint32_t>(nowUs - g_lastSampleUs) >= SAMPLE_PERIOD_US * 4) {
      g_lastSampleUs = nowUs;
    }

    float ax = 0.0f;
    float ay = 0.0f;
    float az = 0.0f;
    if (imuReadAccelG(ax, ay, az)) {
      Serial.printf("%.4f,%.4f,%.4f\n", ax, ay, az);
    } else if (nowMs - g_lastImuWarnMs >= 5000) {
      g_lastImuWarnMs = nowMs;
      Serial.println("# [DATA_FORWARDER] Cho ket noi MPU6050 tai I2C 0x68...");
    }
  }
#else
  bleLoop();
  pollSerialCommands();

  // 1. Nút SOS giữ >= SOS_HOLD_MS -> gửi cảnh báo tức thì
  if (sosButtonPoll()) {
    const uint8_t bat = batteryReadPercent();
    Serial.println("# [SOS] Da giu nut du 2s -> gui canh bao SOS");
    bleSendEvent(g_currentActivity, 0, g_lastFallConf, bat, 1, ALERT_MAX_RETRIES);
    g_lastHeartbeatMs = nowMs;
  }

  // 2. Lấy mẫu IMU 50 Hz và đẩy qua TinyML
  if (static_cast<uint32_t>(nowUs - g_lastSampleUs) >= SAMPLE_PERIOD_US) {
    g_lastSampleUs += SAMPLE_PERIOD_US;
    if (static_cast<uint32_t>(nowUs - g_lastSampleUs) >= SAMPLE_PERIOD_US * 4) {
      g_lastSampleUs = nowUs;
    }

    float ax = 0.0f;
    float ay = 0.0f;
    float az = 0.0f;
    if (imuReadAccelG(ax, ay, az)) {
      if (g_streamRaw) {
        Serial.printf("%.4f,%.4f,%.4f\n", ax, ay, az);
      }
      uint8_t act = ACT_WALK;
      float fallConf = 0.0f;
      uint32_t inferUs = 0;
      if (tinymlPushSample(ax, ay, az, act, fallConf, inferUs)) {
        g_currentActivity = act;
        g_lastFallConf = fallConf;

        const bool isFall = (act == ACT_FALL && fallConf >= FALL_CONF_THRESHOLD);
        if (isFall && (nowMs - g_lastFallAlertMs >= FALL_COOLDOWN_MS)) {
          g_lastFallAlertMs = nowMs;
          const uint8_t bat = batteryReadPercent();
          Serial.printf("# [TinyML] Phat hien NGA! conf=%.2f infer=%lu us\n",
                        fallConf,
                        static_cast<unsigned long>(inferUs));
          bleSendEvent(ACT_FALL, 1, fallConf, bat, 0, ALERT_MAX_RETRIES);
          g_lastHeartbeatMs = nowMs;
        }
      }
    }
  }

  // 3. Nhịp tín hiệu định kỳ mỗi HEARTBEAT_INTERVAL_MS (10 s)
  if (nowMs - g_lastHeartbeatMs >= HEARTBEAT_INTERVAL_MS) {
    g_lastHeartbeatMs = nowMs;
    const uint8_t bat = batteryReadPercent();
    bleSendEvent(g_currentActivity, 0, g_lastFallConf, bat, 0, HEARTBEAT_MAX_RETRIES);
  }
#endif
}
