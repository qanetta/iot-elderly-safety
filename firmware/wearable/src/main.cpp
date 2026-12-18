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

#ifndef WIFI_COLLECT_MODE
#define WIFI_COLLECT_MODE 0
#endif
#ifndef WIFI_AP_MODE
#define WIFI_AP_MODE 0
#endif

#if WIFI_COLLECT_MODE
#include <WiFi.h>
#include <WiFiUdp.h>
#endif

// Thiết bị đeo (Wearable-W01, ESP32-C3 SuperMini) – Người 1 (CV16, CV19, CV30)

namespace {
constexpr uint32_t SAMPLE_PERIOD_US = 1000000UL / SAMPLE_RATE_HZ;
constexpr uint32_t FALL_COOLDOWN_MS = 5000;
constexpr uint8_t HEARTBEAT_MAX_RETRIES = 3;
constexpr uint8_t ALERT_MAX_RETRIES = 10;

uint32_t g_lastSampleUs = 0;
uint32_t g_lastHeartbeatMs = 0;
uint32_t g_lastFallAlertMs = 0;
uint32_t g_lastImuWarnMs = 0;

uint8_t g_currentActivity = ACT_WALK;
float g_lastFallConf = 0.0f;
bool g_streamRaw = false;

#if WIFI_COLLECT_MODE
#if WIFI_AP_MODE
WiFiServer g_tcpServer(UDP_TARGET_PORT);
WiFiClient g_tcpClient;

void setupWifiCollect() {
  WiFi.persistent(false);
  WiFi.mode(WIFI_AP);
  const bool ok = WiFi.softAP(WIFI_AP_SSID, WIFI_AP_PASSWORD, 6);
  WiFi.setTxPower(WIFI_POWER_8_5dBm);
  WiFi.setSleep(false);
  g_tcpServer.begin();
  if (ok) {
    Serial.printf("# [WIFI-AP] Dang phat '%s' (pass='%s') IP=%s:%d\n",
                  WIFI_AP_SSID,
                  WIFI_AP_PASSWORD,
                  WiFi.softAPIP().toString().c_str(),
                  UDP_TARGET_PORT);
  } else {
    Serial.println("# [WIFI-AP] Loi khoi tao SoftAP!");
  }
}

void pollWifiClient() {
  if (!g_tcpClient || !g_tcpClient.connected()) {
    WiFiClient next = g_tcpServer.available();
    if (next) {
      g_tcpClient.stop();
      g_tcpClient = next;
      g_tcpClient.setNoDelay(true);
      Serial.printf("# [WIFI-AP] Laptop da ket noi (%s)\n", g_tcpClient.remoteIP().toString().c_str());
    }
  }
}

void sendWirelessLine(const char* text, int len) {
  if (len <= 0) {
    return;
  }
  pollWifiClient();
  if (g_tcpClient && g_tcpClient.connected()) {
    g_tcpClient.write(reinterpret_cast<const uint8_t*>(text), static_cast<size_t>(len));
  }
}
#else
WiFiUDP g_udp;
IPAddress g_udpTargetIp;
bool g_udpHostValid = false;
uint32_t g_lastWifiWarnMs = 0;

uint8_t g_lastDisconnectReason = 0;

void onWifiEvent(WiFiEvent_t event, WiFiEventInfo_t info) {
  if (event == ARDUINO_EVENT_WIFI_STA_DISCONNECTED) {
    g_lastDisconnectReason = info.wifi_sta_disconnected.reason;
  }
}

void setupWifiCollect() {
  WiFi.onEvent(onWifiEvent, ARDUINO_EVENT_WIFI_STA_DISCONNECTED);
  WiFi.persistent(false);
  WiFi.mode(WIFI_STA);
  delay(100);

  const int nNet = WiFi.scanNetworks();
  bool foundTarget = false;
  Serial.printf("# [WIFI] Quet thay %d mang 2.4GHz:\n", nNet);
  for (int i = 0; i < nNet; ++i) {
    const String ssid = WiFi.SSID(i);
    if (ssid == WIFI_SSID) {
      foundTarget = true;
    }
    if (ssid == WIFI_SSID || i < 5) {
      Serial.printf("#   - '%s' RSSI=%d dBm ch=%d enc=%d\n",
                    ssid.c_str(),
                    WiFi.RSSI(i),
                    WiFi.channel(i),
                    static_cast<int>(WiFi.encryptionType(i)));
    }
  }
  if (!foundTarget) {
    Serial.printf("# [WIFI] CANH BAO: Khong thay '%s' o bang tan 2.4GHz!\n", WIFI_SSID);
  }
  WiFi.scanDelete();

  g_lastDisconnectReason = 0;
  WiFi.setAutoReconnect(true);
  WiFi.begin(WIFI_SSID, WIFI_PASSWORD);
  // Dat TX power va tat sleep SAU WiFi.begin() de driver ESP32-C3 ap dung dung
  WiFi.setTxPower(WIFI_POWER_8_5dBm);
  WiFi.setSleep(false);
  Serial.printf("# [WIFI] Dang ket noi '%s'", WIFI_SSID);
  const uint32_t startMs = millis();
  while (WiFi.status() != WL_CONNECTED && (millis() - startMs) < 15000) {
    delay(250);
    Serial.print(".");
  }
  Serial.println();

  g_udpHostValid = g_udpTargetIp.fromString(UDP_TARGET_HOST);
  g_udp.begin(UDP_TARGET_PORT);
  if (WiFi.status() == WL_CONNECTED) {
    Serial.printf("# [WIFI] Da ket noi IP=%s -> gui UDP 50Hz toi %s:%d\n",
                  WiFi.localIP().toString().c_str(),
                  UDP_TARGET_HOST,
                  UDP_TARGET_PORT);
  } else {
    Serial.printf("# [WIFI] Chua ket noi duoc (status=%d, reason=%u). Kiem tra mat khau/Hotspot!\n",
                  static_cast<int>(WiFi.status()),
                  static_cast<unsigned>(g_lastDisconnectReason));
  }
}

void sendWirelessLine(const char* text, int len) {
  if (len <= 0 || WiFi.status() != WL_CONNECTED) {
    return;
  }
  if (g_udpHostValid) {
    g_udp.beginPacket(g_udpTargetIp, UDP_TARGET_PORT);
  } else {
    g_udp.beginPacket(UDP_TARGET_HOST, UDP_TARGET_PORT);
  }
  g_udp.write(reinterpret_cast<const uint8_t*>(text), static_cast<size_t>(len));
  g_udp.endPacket();
}
#endif
#endif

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
  const char* modeLabel = WIFI_COLLECT_MODE
                            ? "WIFI_UDP_COLLECT"
                            : (DATA_FORWARDER_MODE ? "DATA_FORWARDER" : "BLE_INFER");
  Serial.printf("# Wearable %s khoi dong, protocol v%d, mode=%s\n",
                NODE_ID,
                PROTOCOL_VERSION,
                modeLabel);

  imuInit();

#if WIFI_COLLECT_MODE
  batteryInit();
  setupWifiCollect();
#elif !DATA_FORWARDER_MODE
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

#if WIFI_COLLECT_MODE
  // Chế độ thu dữ liệu không dây 50 Hz qua Wi-Fi (chạy bằng pin, không cần dây usb-c)
#if WIFI_AP_MODE
  pollWifiClient();
#endif
  if (static_cast<uint32_t>(nowUs - g_lastSampleUs) >= SAMPLE_PERIOD_US) {
    g_lastSampleUs += SAMPLE_PERIOD_US;
    if (static_cast<uint32_t>(nowUs - g_lastSampleUs) >= SAMPLE_PERIOD_US * 4) {
      g_lastSampleUs = nowUs;
    }

    float ax = 0.0f;
    float ay = 0.0f;
    float az = 0.0f;
    if (imuReadAccelG(ax, ay, az)) {
      char line[48];
      const int n = snprintf(line, sizeof(line), "%.4f,%.4f,%.4f\n", ax, ay, az);
#if WIFI_AP_MODE
      sendWirelessLine(line, n);
#else
      if (WiFi.status() == WL_CONNECTED) {
        sendWirelessLine(line, n);
      } else if (nowMs - g_lastWifiWarnMs >= 5000) {
        g_lastWifiWarnMs = nowMs;
        Serial.println("# [WIFI] Mat ket noi Wi-Fi, dang cho tu ket noi lai...");
      }
#endif
    } else if (nowMs - g_lastImuWarnMs >= 5000) {
      g_lastImuWarnMs = nowMs;
      Serial.println("# [WIFI_COLLECT] Cho ket noi MPU6050 tai I2C 0x68...");
    }
  }

  // Gửi nhịp kiểm tra pin định kỳ mỗi 10 s (bắt đầu bằng '#' để script thu tự bỏ qua)
  if (nowMs - g_lastHeartbeatMs >= HEARTBEAT_INTERVAL_MS) {
    g_lastHeartbeatMs = nowMs;
    float vbat = 0.0f;
    const uint8_t pct = batteryReadPercent(&vbat);
    char hb[64];
    const int n = snprintf(hb, sizeof(hb), "# [BAT] %u%% (%.2fV)\n", pct, vbat);
    sendWirelessLine(hb, n);
  }
#elif DATA_FORWARDER_MODE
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

        const char* actLabel = (act == ACT_FALL) ? "fall"
                             : (act == ACT_SIT)  ? "sit"
                             : (act == ACT_LIE)  ? "lie"
                                                 : "walk";
        Serial.printf("# [TinyML] act=%s fall_conf=%.2f infer=%lu us (%.2f ms)\n",
                      actLabel,
                      fallConf,
                      static_cast<unsigned long>(inferUs),
                      static_cast<float>(inferUs) / 1000.0f);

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
