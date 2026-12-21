#include "ble_link.h"

#include <Arduino.h>
#include <NimBLEDevice.h>
#include <cstring>

#include "config.h"
#include "protocol.h"

namespace {
constexpr uint32_t RECONNECT_DELAY_MS = 1000;  // chờ trước khi quét lại sau khi rớt/nối hỏng

enum class LinkState : uint8_t { Idle, Scanning, Found, Connected };

struct BleRx {
  uint8_t len;
  uint8_t data[sizeof(WearablePacket)];
};

QueueHandle_t g_rxQueue = nullptr;
NimBLEClient* g_client = nullptr;
NimBLERemoteCharacteristic* g_ackChar = nullptr;

volatile LinkState g_state = LinkState::Idle;
NimBLEAddress g_target;
volatile bool g_disconnectedFlag = false;
volatile uint32_t g_badLen = 0;
uint32_t g_retryAt = 0;

// Theo dõi seq của thiết bị đeo để đếm mất gói và bỏ gói gửi lại
bool g_hasSeq = false;
uint32_t g_lastSeq = 0;
uint32_t g_received = 0;
uint32_t g_lost = 0;
uint32_t g_ackSeq = 0;  // seq của gói ACK Bridge gửi đi

const char* activityName(uint8_t a) {
  switch (a) {
    case ACT_WALK: return "walk";
    case ACT_SIT: return "sit";
    case ACT_LIE: return "lie";
    case ACT_FALL: return "fall";
    default: return "unknown";
  }
}

// ---- Callback chạy trong task của NimBLE: chỉ đặt cờ / copy vào hàng đợi ----
class ScanCallbacks : public NimBLEAdvertisedDeviceCallbacks {
  void onResult(NimBLEAdvertisedDevice* dev) override {
    if (g_state != LinkState::Scanning) return;
    if (!dev->isAdvertisingService(NimBLEUUID(BLE_SERVICE_UUID))) return;
    g_target = dev->getAddress();
    g_state = LinkState::Found;
    NimBLEDevice::getScan()->stop();
  }
};

class ClientCallbacks : public NimBLEClientCallbacks {
  void onDisconnect(NimBLEClient* /*client*/) override { g_disconnectedFlag = true; }
};

void onNotify(NimBLERemoteCharacteristic* /*chr*/, uint8_t* data, size_t len, bool /*isNotify*/) {
  if (len != sizeof(WearablePacket)) {
    g_badLen = len;
    return;
  }
  BleRx item;
  item.len = static_cast<uint8_t>(len);
  std::memcpy(item.data, data, len);
  xQueueSend(g_rxQueue, &item, 0);
}

ScanCallbacks g_scanCb;
ClientCallbacks g_clientCb;

// ---- Phần chạy trong loop() ----
void startScan() {
  NimBLEScan* scan = NimBLEDevice::getScan();
  if (scan->isScanning()) return;
  g_state = LinkState::Scanning;
  // Quét 0 s = quét liên tục đến khi stop(). Cửa sổ 50/100 ms để chừa thời gian radio cho ESP-NOW.
  scan->start(0, nullptr, false);
  Serial.printf("# [BLE] Dang tim thiet bi deo '%s'...\n", BLE_DEVICE_NAME);
}

bool connectTarget() {
  Serial.printf("# [BLE] Thay thiet bi deo %s, dang ket noi...\n", g_target.toString().c_str());
  if (!g_client->connect(g_target)) {
    Serial.println("# [BLE] Ket noi that bai");
    return false;
  }
  NimBLERemoteService* svc = g_client->getService(BLE_SERVICE_UUID);
  if (svc == nullptr) {
    Serial.println("# [BLE] Khong thay service, sai firmware thiet bi deo?");
    g_client->disconnect();
    return false;
  }
  NimBLERemoteCharacteristic* evt = svc->getCharacteristic(BLE_EVENT_CHAR_UUID);
  g_ackChar = svc->getCharacteristic(BLE_ACK_CHAR_UUID);
  if (evt == nullptr || g_ackChar == nullptr || !evt->canNotify()) {
    Serial.println("# [BLE] Thieu characteristic event/ack");
    g_client->disconnect();
    return false;
  }
  if (!evt->subscribe(true, onNotify)) {
    Serial.println("# [BLE] Dang ky notify that bai");
    g_client->disconnect();
    return false;
  }
  Serial.println("# [BLE] Da ket noi thiet bi deo, dang nhan goi");
  return true;
}

void sendAck(uint32_t ackSeq) {
  if (g_ackChar == nullptr || !g_client->isConnected()) return;
  AckPacket ack = {};
  ack.hdr.version = PROTOCOL_VERSION;
  ack.hdr.type = PKT_ACK;
  std::strncpy(ack.hdr.node_id, NODE_ID, sizeof(ack.hdr.node_id) - 1);
  ack.hdr.seq = ++g_ackSeq;
  ack.ack_seq = ackSeq;
  // Ghi có phản hồi: biết chắc thiết bị đeo đã nhận ACK
  if (!g_ackChar->writeValue(reinterpret_cast<const uint8_t*>(&ack), sizeof(ack), true)) {
    Serial.printf("# [BLE] Gui ACK seq=%lu that bai\n", static_cast<unsigned long>(ackSeq));
  }
}

void handlePacket(const WearablePacket& p) {
  if (p.hdr.version != PROTOCOL_VERSION || p.hdr.type != PKT_WEARABLE) {
    Serial.printf("# [BLE] Bo goi sai version/type (%u/%u)\n", p.hdr.version, p.hdr.type);
    return;
  }
  char id[4];
  std::memcpy(id, p.hdr.node_id, 3);
  id[3] = '\0';
  const uint32_t seq = p.hdr.seq;

  // ACK trước để thiết bị đeo không gửi lại
  sendAck(seq);

  if (g_hasSeq && seq == g_lastSeq) {
    Serial.printf("# [BLE] Goi lap seq=%lu (thiet bi deo gui lai), da ACK lai\n", static_cast<unsigned long>(seq));
    return;
  }
  if (g_hasSeq) {
    if (seq > g_lastSeq + 1) {
      const uint32_t gap = seq - g_lastSeq - 1;
      g_lost += gap;
      Serial.printf("# %s mat %lu goi (seq %lu..%lu), tong mat %lu/%lu\n", id, static_cast<unsigned long>(gap),
                    static_cast<unsigned long>(g_lastSeq + 1), static_cast<unsigned long>(seq - 1),
                    static_cast<unsigned long>(g_lost), static_cast<unsigned long>(g_received + g_lost + 1));
    } else if (seq < g_lastSeq) {
      Serial.printf("# %s vua khoi dong lai (seq %lu -> %lu)\n", id, static_cast<unsigned long>(g_lastSeq),
                    static_cast<unsigned long>(seq));
    }
  }
  g_hasSeq = true;
  g_lastSeq = seq;
  g_received++;

  Serial.printf(
      "{\"type\":\"wearable\",\"node_id\":\"%s\",\"seq\":%lu,\"activity\":\"%s\",\"fall\":%u,\"fall_conf\":%.2f,"
      "\"battery\":%u,\"sos\":%u}\n",
      id, static_cast<unsigned long>(seq), activityName(p.activity), p.fall ? 1 : 0,
      static_cast<double>(p.fall_conf), p.battery, p.sos ? 1 : 0);
}
}  // namespace

void bleInit() {
  g_rxQueue = xQueueCreate(8, sizeof(BleRx));
  NimBLEDevice::init("B01-Bridge");

  NimBLEScan* scan = NimBLEDevice::getScan();
  scan->setAdvertisedDeviceCallbacks(&g_scanCb, false);
  scan->setActiveScan(true);
  scan->setInterval(100);
  scan->setWindow(50);

  g_client = NimBLEDevice::createClient();
  g_client->setClientCallbacks(&g_clientCb, false);
  g_client->setConnectTimeout(5);  // giây

  startScan();
}

void bleLoop() {
  // Gói đã nhận từ callback notify
  BleRx item;
  while (xQueueReceive(g_rxQueue, &item, 0) == pdTRUE) {
    WearablePacket p;
    std::memcpy(&p, item.data, sizeof(p));
    handlePacket(p);
  }
  if (g_badLen != 0) {
    Serial.printf("# [BLE] Bo goi sai kich thuoc (%lu byte, can %u)\n", static_cast<unsigned long>(g_badLen),
                  static_cast<unsigned>(sizeof(WearablePacket)));
    g_badLen = 0;
  }

  if (g_disconnectedFlag) {
    g_disconnectedFlag = false;
    g_ackChar = nullptr;
    g_state = LinkState::Idle;
    g_retryAt = millis() + RECONNECT_DELAY_MS;
    Serial.println("# [BLE] Mat ket noi thiet bi deo, se tim lai");
  }

  switch (g_state) {
    case LinkState::Idle:
      if (static_cast<int32_t>(millis() - g_retryAt) >= 0) startScan();
      break;
    case LinkState::Found:
      // connect() chặn tối đa vài giây; chỉ xảy ra khi vừa tìm thấy thiết bị
      if (connectTarget()) {
        g_state = LinkState::Connected;
      } else {
        g_state = LinkState::Idle;
        g_retryAt = millis() + RECONNECT_DELAY_MS;
      }
      break;
    case LinkState::Scanning:
    case LinkState::Connected:
      break;
  }
}
