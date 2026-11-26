#include "ble_link.h"

#include <Arduino.h>
#include <NimBLEDevice.h>
#include <cstring>

#if __has_include("config.h")
#include "config.h"
#endif
#include "protocol.h"

#ifndef NODE_ID
#define NODE_ID "W01"
#endif

namespace {
constexpr uint32_t BLE_RETRY_INTERVAL_MS = 500;

NimBLECharacteristic* g_eventChar = nullptr;
portMUX_TYPE g_bleMux = portMUX_INITIALIZER_UNLOCKED;

bool g_connected = false;
uint32_t g_nextSeq = 1;

// Trạng thái chờ AckPacket từ Bridge
bool g_waitingAck = false;
WearablePacket g_pendingPkt = {};
uint8_t g_retriesLeft = 0;
uint32_t g_lastSendMs = 0;

// Cờ để in log từ vòng lặp chính (tránh gọi Serial từ task của NimBLE)
volatile bool g_evtConnectedLog = false;
volatile bool g_evtDisconnectedLog = false;
volatile bool g_ackMatchedLog = false;
volatile uint32_t g_ackMatchedSeq = 0;
volatile uint32_t g_ackOtherSeq = 0;
volatile bool g_ackOtherLog = false;
volatile size_t g_ackInvalidLen = 0;

const char* activityName(uint8_t act) {
  switch (act) {
    case ACT_WALK: return "walk";
    case ACT_SIT: return "sit";
    case ACT_LIE: return "lie";
    case ACT_FALL: return "fall";
    default: return "unknown";
  }
}

class ServerCallbacks : public NimBLEServerCallbacks {
  void onConnect(NimBLEServer* /*pServer*/) override {
    portENTER_CRITICAL(&g_bleMux);
    g_connected = true;
    g_evtConnectedLog = true;
    portEXIT_CRITICAL(&g_bleMux);
  }

  void onDisconnect(NimBLEServer* /*pServer*/) override {
    portENTER_CRITICAL(&g_bleMux);
    g_connected = false;
    g_waitingAck = false;
    g_evtDisconnectedLog = true;
    portEXIT_CRITICAL(&g_bleMux);
    NimBLEDevice::startAdvertising();
  }
};

class AckCallbacks : public NimBLECharacteristicCallbacks {
  void onWrite(NimBLECharacteristic* pCharacteristic) override {
    const std::string raw = pCharacteristic->getValue();
    if (raw.size() != sizeof(AckPacket)) {
      g_ackInvalidLen = raw.size();
      return;
    }

    AckPacket ack = {};
    std::memcpy(&ack, raw.data(), sizeof(AckPacket));
    if (ack.hdr.version != PROTOCOL_VERSION || ack.hdr.type != PKT_ACK) {
      g_ackInvalidLen = raw.size();
      return;
    }

    portENTER_CRITICAL(&g_bleMux);
    if (g_waitingAck && ack.ack_seq == g_pendingPkt.hdr.seq) {
      g_waitingAck = false;
      g_retriesLeft = 0;
      g_ackMatchedSeq = ack.ack_seq;
      g_ackMatchedLog = true;
    } else {
      g_ackOtherSeq = ack.ack_seq;
      g_ackOtherLog = true;
    }
    portEXIT_CRITICAL(&g_bleMux);
  }
};

void sendPacketNow(const WearablePacket& pkt) {
  if (g_eventChar == nullptr) {
    return;
  }
  g_eventChar->setValue(reinterpret_cast<const uint8_t*>(&pkt), sizeof(WearablePacket));
  if (bleIsConnected()) {
    g_eventChar->notify();
  }
}
}  // namespace

void bleInit() {
  NimBLEDevice::init(BLE_DEVICE_NAME);
  NimBLEDevice::setPower(ESP_PWR_LVL_P9);

  NimBLEServer* pServer = NimBLEDevice::createServer();
  pServer->setCallbacks(new ServerCallbacks());

  NimBLEService* pService = pServer->createService(BLE_SERVICE_UUID);
  g_eventChar = pService->createCharacteristic(
      BLE_EVENT_CHAR_UUID,
      NIMBLE_PROPERTY::READ | NIMBLE_PROPERTY::NOTIFY);

  NimBLECharacteristic* pAckChar = pService->createCharacteristic(
      BLE_ACK_CHAR_UUID,
      NIMBLE_PROPERTY::WRITE | NIMBLE_PROPERTY::WRITE_NR);
  pAckChar->setCallbacks(new AckCallbacks());

  pService->start();

  NimBLEAdvertising* pAdv = NimBLEDevice::getAdvertising();
  pAdv->addServiceUUID(BLE_SERVICE_UUID);
  pAdv->setScanResponse(true);
  NimBLEDevice::startAdvertising();

  Serial.printf("# [BLE] Dang quang ba '%s' (Service %s)\n", BLE_DEVICE_NAME, BLE_SERVICE_UUID);
}

bool bleIsConnected() {
  portENTER_CRITICAL(&g_bleMux);
  const bool conn = g_connected;
  portEXIT_CRITICAL(&g_bleMux);
  return conn;
}

uint32_t bleSendEvent(uint8_t activity,
                      uint8_t fall,
                      float fallConf,
                      uint8_t battery,
                      uint8_t sos,
                      uint8_t maxRetries) {
  WearablePacket pkt = {};
  pkt.hdr.version = PROTOCOL_VERSION;
  pkt.hdr.type = PKT_WEARABLE;
  std::strncpy(pkt.hdr.node_id, NODE_ID, sizeof(pkt.hdr.node_id) - 1);
  pkt.hdr.seq = g_nextSeq++;
  pkt.activity = activity;
  pkt.fall = fall;
  pkt.fall_conf = fallConf;
  pkt.battery = battery;
  pkt.sos = sos;

  const bool connected = bleIsConnected();
  sendPacketNow(pkt);

  portENTER_CRITICAL(&g_bleMux);
  if (connected && maxRetries > 0) {
    g_pendingPkt = pkt;
    g_waitingAck = true;
    g_retriesLeft = maxRetries;
    g_lastSendMs = millis();
  } else {
    g_waitingAck = false;
    g_retriesLeft = 0;
  }
  portEXIT_CRITICAL(&g_bleMux);

  Serial.printf(
      "# [BLE] Gui seq=%lu act=%s fall=%u conf=%.2f bat=%u%% sos=%u (%s)\n",
      static_cast<unsigned long>(pkt.hdr.seq),
      activityName(pkt.activity),
      pkt.fall,
      pkt.fall_conf,
      pkt.battery,
      pkt.sos,
      connected ? "da notify" : "chua co client, da luu value");

  return pkt.hdr.seq;
}

void bleLoop() {
  bool logConn = false;
  bool logDisc = false;
  bool logAckOk = false;
  uint32_t ackOkSeq = 0;
  bool logAckOther = false;
  uint32_t ackOtherSeq = 0;
  size_t invalidLen = 0;

  bool needRetry = false;
  bool retryExhausted = false;
  WearablePacket retryPkt = {};
  uint8_t retriesLeftAfter = 0;

  const uint32_t now = millis();

  portENTER_CRITICAL(&g_bleMux);
  if (g_evtConnectedLog) {
    logConn = true;
    g_evtConnectedLog = false;
  }
  if (g_evtDisconnectedLog) {
    logDisc = true;
    g_evtDisconnectedLog = false;
  }
  if (g_ackMatchedLog) {
    logAckOk = true;
    ackOkSeq = g_ackMatchedSeq;
    g_ackMatchedLog = false;
  }
  if (g_ackOtherLog) {
    logAckOther = true;
    ackOtherSeq = g_ackOtherSeq;
    g_ackOtherLog = false;
  }
  if (g_ackInvalidLen > 0) {
    invalidLen = g_ackInvalidLen;
    g_ackInvalidLen = 0;
  }

  if (g_connected && g_waitingAck && (now - g_lastSendMs >= BLE_RETRY_INTERVAL_MS)) {
    if (g_retriesLeft > 0) {
      --g_retriesLeft;
      retriesLeftAfter = g_retriesLeft;
      retryPkt = g_pendingPkt;
      g_lastSendMs = now;
      needRetry = true;
    } else {
      g_waitingAck = false;
      retryPkt = g_pendingPkt;
      retryExhausted = true;
    }
  }
  portEXIT_CRITICAL(&g_bleMux);

  if (logConn) {
    Serial.println("# [BLE] Client da ket noi");
  }
  if (logDisc) {
    Serial.println("# [BLE] Client ngat ket noi, bat lai quang ba");
  }
  if (logAckOk) {
    Serial.printf("# [BLE] Nhan ACK hop le cho seq=%lu\n", static_cast<unsigned long>(ackOkSeq));
  }
  if (logAckOther) {
    Serial.printf("# [BLE] Nhan ACK cho seq=%lu (khong khop goi dang cho)\n",
                  static_cast<unsigned long>(ackOtherSeq));
  }
  if (invalidLen > 0) {
    Serial.printf("# [BLE] Goi ACK khong hop le (len=%u, can %u bytes)\n",
                  static_cast<unsigned>(invalidLen),
                  static_cast<unsigned>(sizeof(AckPacket)));
  }

  if (needRetry) {
    sendPacketNow(retryPkt);
    Serial.printf("# [BLE] Gui lai seq=%lu (con %u lan)\n",
                  static_cast<unsigned long>(retryPkt.hdr.seq),
                  retriesLeftAfter);
  } else if (retryExhausted) {
    Serial.printf("# [BLE] Het luot gui lai cho seq=%lu, khong nhan duoc ACK\n",
                  static_cast<unsigned long>(retryPkt.hdr.seq));
  }
}
