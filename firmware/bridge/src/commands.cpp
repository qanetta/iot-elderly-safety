#include "commands.h"

#include <Arduino.h>
#include <ArduinoJson.h>
#include <cstring>

#include "config.h"
#include "espnow_link.h"
#include "protocol.h"

namespace {
constexpr int QUEUE_LEN = 4;

struct Pending {
  char to[4];
  char method[12];
  uint8_t methodCode;
  bool param;
  bool hasId;
  long id;
  uint32_t seq;      // seq của CommandPacket, node trả về trong AckPacket.ack_seq
  uint8_t tries;
  uint32_t lastSendMs;
  bool acked;
};

Pending g_queue[QUEUE_LEN];
int g_head = 0;
int g_count = 0;
uint32_t g_seq = 0;  // bộ đếm seq các gói Bridge gửi đi

int methodCode(const char* m) {
  if (std::strcmp(m, "setBuzzer") == 0) return CMD_SET_BUZZER;
  if (std::strcmp(m, "setLight") == 0) return CMD_SET_LIGHT;
  if (std::strcmp(m, "setValve") == 0) return CMD_SET_VALVE;
  return -1;
}

void printResult(const char* to, const char* method, bool param, bool hasId, long id, bool ok, uint8_t tries,
                 const char* err) {
  JsonDocument doc;
  doc["type"] = "cmd_result";
  doc["to"] = to;
  doc["method"] = method;
  doc["params"] = param;
  if (hasId) doc["id"] = id;
  doc["ok"] = ok ? 1 : 0;
  doc["tries"] = tries;
  if (err != nullptr) doc["err"] = err;
  serializeJson(doc, Serial);
  Serial.print('\n');
}

void finishHead(bool ok, const char* err) {
  Pending& p = g_queue[g_head];
  printResult(p.to, p.method, p.param, p.hasId, p.id, ok, p.tries, err);
  g_head = (g_head + 1) % QUEUE_LEN;
  g_count--;
}

void sendHead() {
  Pending& p = g_queue[g_head];
  if (p.tries == 0) p.seq = ++g_seq;  // gửi lại giữ nguyên seq để node nhận ra lệnh trùng

  CommandPacket pkt = {};
  pkt.hdr.version = PROTOCOL_VERSION;
  pkt.hdr.type = PKT_COMMAND;
  std::strncpy(pkt.hdr.node_id, NODE_ID, sizeof(pkt.hdr.node_id) - 1);
  pkt.hdr.seq = p.seq;
  std::memcpy(pkt.to, p.to, sizeof(pkt.to));
  pkt.method = p.methodCode;
  pkt.param = p.param ? 1 : 0;

  p.tries++;
  p.lastSendMs = millis();
  espnowSendToNode(p.to, &pkt, sizeof(pkt));
  if (p.tries > 1) {
    Serial.printf("# gui lai lenh %s toi %s lan %u\n", p.method, p.to, p.tries);
  }
}
}  // namespace

void cmdHandleLine(const char* line) {
  JsonDocument doc;
  const DeserializationError err = deserializeJson(doc, line);
  if (err) {
    Serial.printf("# lenh JSON loi (%s): %s\n", err.c_str(), line);
    return;
  }

  const char* to = doc["to"] | "";
  const char* method = doc["method"] | "";
  const bool hasId = doc["id"].is<long>();
  const long id = doc["id"] | 0L;

  // params: true/false hoặc 1/0
  bool param = false;
  JsonVariant pv = doc["params"];
  if (pv.is<bool>()) {
    param = pv.as<bool>();
  } else if (pv.is<long>()) {
    param = pv.as<long>() != 0;
  }

  if (std::strlen(to) == 0 || std::strlen(to) > 3) {
    printResult(to, method, param, hasId, id, false, 0, "bad_to");
    return;
  }
  const int code = methodCode(method);
  if (code < 0) {
    printResult(to, method, param, hasId, id, false, 0, "bad_method");
    return;
  }
  if (!espnowKnowsNode(to)) {
    // Bridge chỉ biết MAC của node sau khi nhận gói đầu tiên của node đó
    printResult(to, method, param, hasId, id, false, 0, "unknown_node");
    return;
  }
  if (g_count >= QUEUE_LEN) {
    printResult(to, method, param, hasId, id, false, 0, "busy");
    return;
  }

  Pending& p = g_queue[(g_head + g_count) % QUEUE_LEN];
  p = {};
  std::strncpy(p.to, to, sizeof(p.to) - 1);
  std::strncpy(p.method, method, sizeof(p.method) - 1);
  p.methodCode = static_cast<uint8_t>(code);
  p.param = param;
  p.hasId = hasId;
  p.id = id;
  g_count++;
}

void cmdOnAck(const char* fromNode, uint32_t ackSeq) {
  if (g_count == 0) return;
  Pending& p = g_queue[g_head];
  if (p.tries > 0 && ackSeq == p.seq && std::strncmp(p.to, fromNode, sizeof(p.to)) == 0) {
    p.acked = true;
  }
}

void cmdTick() {
  if (g_count == 0) return;
  Pending& p = g_queue[g_head];
  if (p.acked) {
    finishHead(true, nullptr);
    return;
  }
  if (p.tries == 0) {
    sendHead();
    return;
  }
  if (millis() - p.lastSendMs >= ACK_TIMEOUT_MS) {
    if (p.tries >= MAX_TRIES) {
      finishHead(false, "no_ack");
    } else {
      sendHead();
    }
  }
}
