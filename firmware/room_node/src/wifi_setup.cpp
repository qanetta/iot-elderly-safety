#include <Arduino.h>
#include <ESPmDNS.h>
#include <WiFi.h>
#include <cstring>

#include "station_defaults.h"
#include "wifi_setup.h"

namespace {
bool g_apMode = false;
uint32_t g_staLostSince = 0;

bool ssidConfigured() {
  return std::strlen(WIFI_SSID) > 0 && std::strcmp(WIFI_SSID, "ten-wifi") != 0;
}

bool tryStation() {
  if (!ssidConfigured()) {
    Serial.println("# chua dien WIFI_SSID trong config.h, bo qua buoc noi Wi-Fi");
    return false;
  }
  Serial.printf("# noi Wi-Fi \"%s\" ", WIFI_SSID);
  WiFi.persistent(false);  // không lưu SSID vào flash: lần sau không tự nối lại ngoài ý muốn
  WiFi.mode(WIFI_STA);
  WiFi.setSleep(false);  // tắt tiết kiệm năng lượng: ESP-NOW + web ổn định hơn
  WiFi.begin(WIFI_SSID, WIFI_PASSWORD);

  const uint32_t start = millis();
  while (WiFi.status() != WL_CONNECTED && millis() - start < WIFI_CONNECT_TIMEOUT_MS) {
    delay(250);
    Serial.print('.');
  }
  Serial.println();

  if (WiFi.status() != WL_CONNECTED) {
    Serial.println("# khong noi duoc Wi-Fi (sai ten/mat khau, hotspot tat, hoac la 5 GHz)");
    return false;
  }
  const int ch = WiFi.channel();
  if (ch != WIFI_CHANNEL) {
    Serial.printf("# Wi-Fi \"%s\" dang o kenh %d, ESP-NOW can kenh %d -> khong dung duoc.\n", WIFI_SSID, ch,
                  WIFI_CHANNEL);
    Serial.printf("#   Muon dung Wi-Fi nay: dat WIFI_CHANNEL %d trong config.h cua CA tram va Bridge roi nap lai.\n", ch);
    return false;
  }
  WiFi.setAutoReconnect(true);
  return true;
}

void startAp() {
  // Dừng hẳn phần STA để trạm không tự dò kênh khác (làm rớt ESP-NOW)
  WiFi.setAutoReconnect(false);
  WiFi.disconnect(true, true);  // tắt STA và xóa cấu hình đã nối
  delay(100);
  WiFi.mode(WIFI_AP_STA);  // giữ STA (không nối) để ESP-NOW gửi qua giao diện STA như cũ
  WiFi.softAP(AP_SSID, AP_PASSWORD, WIFI_CHANNEL);
  // Bật lại Wi-Fi làm mặc định bật tiết kiệm điện: phát beacon không đều, iPhone từ chối kết nối.
  WiFi.setSleep(false);
  g_apMode = true;
  Serial.printf("# Tu phat Wi-Fi \"%s\" (mat khau %s), kenh %d. Mo web: http://%s\n", AP_SSID, AP_PASSWORD,
                WIFI_CHANNEL, WiFi.softAPIP().toString().c_str());
}

void startMdns() {
  if (MDNS.begin(MDNS_NAME)) {
    MDNS.addService("http", "tcp", 80);
  }
}
}  // namespace

void wifiSetup() {
  if (tryStation()) {
    g_apMode = false;
    Serial.printf("# Da noi Wi-Fi \"%s\", kenh %d. Mo web: http://%s hoac http://%s.local\n", WIFI_SSID,
                  WiFi.channel(), WiFi.localIP().toString().c_str(), MDNS_NAME);
  } else {
    startAp();
  }
  startMdns();
}

void wifiLoop() {
  if (g_apMode) return;
  if (WiFi.status() == WL_CONNECTED) {
    g_staLostSince = 0;
    return;
  }
  if (g_staLostSince == 0) {
    g_staLostSince = millis();
    Serial.println("# mat Wi-Fi, dang thu noi lai...");
  } else if (millis() - g_staLostSince > STA_LOST_MS) {
    Serial.println("# mat Wi-Fi qua lau, chuyen sang tu phat Wi-Fi");
    startAp();
    startMdns();
  }
}

const char* wifiMode() { return g_apMode ? "ap" : "sta"; }
const char* wifiSsid() { return g_apMode ? AP_SSID : WIFI_SSID; }
String wifiIp() { return g_apMode ? WiFi.softAPIP().toString() : WiFi.localIP().toString(); }
int wifiChannel() { return WiFi.channel(); }
int wifiRssi() { return g_apMode ? 0 : WiFi.RSSI(); }
