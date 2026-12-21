#include "espnow_link.h"

#include <Arduino.h>
#include <WiFi.h>
#include <esp_idf_version.h>
#include <esp_now.h>
#include <cstring>

#include "config.h"

namespace {
QueueHandle_t g_cmdQueue = nullptr;
uint32_t g_seq = 0;
uint32_t g_lastSentMs = 0;

// Biến đếm cập nhật trong callback (task Wi-Fi), in ra ở loop()
volatile uint32_t g_sendFail = 0;
volatile uint32_t g_sendFailLogged = 0;
volatile uint32_t g_sendOk = 0;
volatile uint32_t g_lastOkMs = 0;
volatile uint32_t g_badPackets = 0;
volatile uint32_t g_badPacketsLogged = 0;

void fillHeader(PacketHeader& h, uint8_t type) {
  h.version = PROTOCOL_VERSION;
  h.type = type;
  std::memset(h.node_id, 0, sizeof(h.node_id));
  std::strncpy(h.node_id, NODE_ID, sizeof(h.node_id) - 1);
  h.seq = ++g_seq;
}

bool sendRaw(const void* data, size_t len) {
  const esp_err_t r = esp_now_send(BRIDGE_MAC, static_cast<const uint8_t*>(data), len);
  g_lastSentMs = millis();
  if (r != ESP_OK) {
    Serial.printf("# loi esp_now_send: %d\n", r);
    return false;
  }
  return true;
}

// ---- Callback: chạy trong task Wi-Fi, chỉ copy dữ liệu, không in Serial ----
// Arduino core 2.x (espressif32 6.5.0) và 3.x có chữ ký callback khác nhau.
#if ESP_IDF_VERSION >= ESP_IDF_VERSION_VAL(5, 0, 0)
void onRecv(const esp_now_recv_info_t* /*info*/, const uint8_t* data, int len) {
#else
void onRecv(const uint8_t* /*mac*/, const uint8_t* data, int len) {
#endif
  if (len != static_cast<int>(sizeof(CommandPacket))) {
    g_badPackets = g_badPackets + 1;
    return;
  }
  CommandPacket cmd;
  std::memcpy(&cmd, data, sizeof(cmd));
  if (cmd.hdr.version != PROTOCOL_VERSION || cmd.hdr.type != PKT_COMMAND) {
    g_badPackets = g_badPackets + 1;
    return;
  }
  if (std::strncmp(cmd.to, NODE_ID, sizeof(cmd.to)) != 0) return;  // lệnh cho node khác
  xQueueSend(g_cmdQueue, &cmd, 0);
}

#if ESP_IDF_VERSION >= ESP_IDF_VERSION_VAL(5, 5, 0)
void onSent(const esp_now_send_info_t* /*info*/, esp_now_send_status_t status) {
#else
void onSent(const uint8_t* /*mac*/, esp_now_send_status_t status) {
#endif
  // SUCCESS nghĩa là Bridge đã nhận ở tầng MAC (ACK phần cứng của ESP-NOW)
  if (status == ESP_NOW_SEND_SUCCESS) {
    g_sendOk = g_sendOk + 1;
    g_lastOkMs = millis();
  } else {
    g_sendFail = g_sendFail + 1;
  }
}
}  // namespace

bool espnowInit() {
  // Wi-Fi đã được wifiSetup() bật trước (STA nối router/hotspot, hoặc tự phát AP) ở kênh WIFI_CHANNEL
  Serial.printf("# MAC tram bao dong: %s, kenh hien tai %d\n", WiFi.macAddress().c_str(), WiFi.channel());
  Serial.printf("# Gui toi Bridge: %02X:%02X:%02X:%02X:%02X:%02X\n", BRIDGE_MAC[0], BRIDGE_MAC[1],
                BRIDGE_MAC[2], BRIDGE_MAC[3], BRIDGE_MAC[4], BRIDGE_MAC[5]);

  bool macEmpty = true;
  for (int i = 0; i < 6; ++i) macEmpty = macEmpty && BRIDGE_MAC[i] == 0;
  if (macEmpty) {
    Serial.println("# CANH BAO: BRIDGE_MAC dang la 00:00:..., dien MAC that vao include/config.h");
  }

  g_cmdQueue = xQueueCreate(8, sizeof(CommandPacket));
  if (esp_now_init() != ESP_OK) {
    Serial.println("# loi: esp_now_init that bai");
    return false;
  }
  esp_now_register_recv_cb(onRecv);
  esp_now_register_send_cb(onSent);

  esp_now_peer_info_t peer = {};
  std::memcpy(peer.peer_addr, BRIDGE_MAC, 6);
  peer.channel = 0;  // 0 = kênh hiện tại của Wi-Fi (đã đặt bằng WIFI_CHANNEL)
  peer.ifidx = WIFI_IF_STA;
  peer.encrypt = false;
  if (esp_now_add_peer(&peer) != ESP_OK) {
    Serial.println("# loi: esp_now_add_peer (Bridge)");
    return false;
  }
  return true;
}

bool espnowSendRoom(bool buzzer, bool okPressed) {
  RoomPacket p = {};
  fillHeader(p.hdr, PKT_ROOM);
  p.temp = 0;      // temp, hum, motion, door: mở rộng F04, tạm gửi 0
  p.hum = 0;
  p.motion = 0;
  p.door = 0;
  p.buzzer = buzzer ? 1 : 0;
  p.ok_pressed = okPressed ? 1 : 0;
  Serial.printf("# gui room seq=%lu buzzer=%u ok_pressed=%u\n", static_cast<unsigned long>(p.hdr.seq),
                p.buzzer, p.ok_pressed);
  return sendRaw(&p, sizeof(p));
}

bool espnowSendAck(uint32_t ackSeq) {
  AckPacket a = {};
  fillHeader(a.hdr, PKT_ACK);
  a.ack_seq = ackSeq;
  return sendRaw(&a, sizeof(a));
}

bool espnowPollCommand(CommandPacket& out) {
  return g_cmdQueue != nullptr && xQueueReceive(g_cmdQueue, &out, 0) == pdTRUE;
}

void espnowPrintLogs() {
  if (g_sendFail != g_sendFailLogged) {
    g_sendFailLogged = g_sendFail;
    Serial.printf("# gui toi Bridge THAT BAI (tong %lu lan): Bridge tat, sai MAC hoac lech kenh\n",
                  static_cast<unsigned long>(g_sendFailLogged));
  }
  if (g_badPackets != g_badPacketsLogged) {
    g_badPacketsLogged = g_badPackets;
    Serial.printf("# bo qua %lu goi la (sai kich thuoc hoac sai version)\n",
                  static_cast<unsigned long>(g_badPacketsLogged));
  }
}

uint32_t espnowLastSentMs() { return g_lastSentMs; }

EspnowStats espnowStats() {
  EspnowStats st;
  st.sentOk = g_sendOk;
  st.sentFail = g_sendFail;
  st.lastOkMs = g_lastOkMs;
  return st;
}
