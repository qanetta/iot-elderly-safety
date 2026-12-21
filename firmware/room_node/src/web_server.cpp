#include "web_server.h"

#include <Arduino.h>
#include <WebServer.h>

#include "espnow_link.h"
#include "event_log.h"
#include "station_defaults.h"
#include "station_io.h"
#include "web_page.h"
#include "wifi_setup.h"

namespace {
WebServer g_server(80);
WebActions g_actions = {};

void sendState() {
  const uint32_t now = millis();
  const EspnowStats st = espnowStats();
  const long lastOkAgo = st.lastOkMs == 0 ? -1 : static_cast<long>((now - st.lastOkMs) / 1000);

  // JSON nhỏ, tự ghép chuỗi để không cần thêm thư viện
  String json;
  json.reserve(1600);
  json += "{\"node\":\"" NODE_ID "\"";
  json += ",\"uptime_s\":" + String(now / 1000);
  json += ",\"buzzer\":" + String(ioBuzzerOn() ? 1 : 0);
  json += ",\"light\":" + String(ioLightOn() ? 1 : 0);
  json += ",\"quiet\":" + String(QUIET_MODE ? 1 : 0);
  json += ",\"wifi\":{\"mode\":\"" + String(wifiMode()) + "\",\"ssid\":\"" + String(wifiSsid()) + "\",\"ip\":\"" +
          wifiIp() + "\",\"channel\":" + String(wifiChannel()) + ",\"rssi\":" + String(wifiRssi()) + "}";
  json += ",\"espnow\":{\"ok\":" + String(st.sentOk) + ",\"fail\":" + String(st.sentFail) +
          ",\"last_ok_s_ago\":" + String(lastOkAgo) + "}";
  json += ",\"events\":[";
  for (int i = 0; i < eventCount(); ++i) {
    const EventEntry& e = eventAt(i);
    if (i) json += ',';
    json += "{\"code\":\"" + String(eventCode(e.kind)) + "\",\"ago_s\":" + String((now - e.ms) / 1000) + "}";
  }
  json += "]}";

  g_server.sendHeader("Cache-Control", "no-store");
  g_server.send(200, "application/json", json);
}

void handleOk() {
  if (g_actions.okPressed) g_actions.okPressed(true);
  g_server.send(200, "application/json", "{\"ok\":1}");
}

void handleBuzzerOff() {
  if (g_actions.buzzerOffWeb) g_actions.buzzerOffWeb();
  g_server.send(200, "application/json", "{\"ok\":1}");
}
}  // namespace

void webInit(const WebActions& actions) {
  g_actions = actions;
  g_server.on("/", HTTP_GET, [] { g_server.send_P(200, "text/html; charset=utf-8", WEB_PAGE); });
  g_server.on("/api/state", HTTP_GET, sendState);
  g_server.on("/api/ok", HTTP_POST, handleOk);
  g_server.on("/api/buzzer_off", HTTP_POST, handleBuzzerOff);
  g_server.onNotFound([] { g_server.send(404, "text/plain", "Khong co trang nay"); });
  g_server.begin();
  Serial.println("# Webserver chay o cong 80");
}

void webLoop() { g_server.handleClient(); }
