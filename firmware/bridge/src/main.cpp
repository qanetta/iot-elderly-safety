// Bridge (YoloUNO #1) – Người 2
// CV10, CV21, CV23, CV24: nhận ESP-NOW từ trạm báo động, in mỗi gói thành MỘT DÒNG JSON trên USB serial;
// đọc lệnh JSON từ Gateway, gửi CommandPacket xuống node, chờ ACK, gửi lại tối đa 3 lần.
// Dòng bắt đầu bằng '#' là log gỡ lỗi, Gateway bỏ qua.
// CV31: nhận BLE từ thiết bị đeo W01 (Bridge là BLE client), ACK từng gói, in dòng JSON "wearable".

#include <Arduino.h>
#if __has_include("config.h")
#include "config.h"
#else
#error "Chua co include/config.h: copy include/config.example.h thanh config.h roi dien"
#endif
#include <cstring>

#include "ble_link.h"
#include "commands.h"
#include "espnow_link.h"
#include "protocol.h"

namespace {
constexpr size_t CMD_LINE_MAX = 256;
char g_line[CMD_LINE_MAX];
size_t g_lineLen = 0;
bool g_lineOverflow = false;

void copyNodeId(char out[5], const char in[4]) {
  std::memcpy(out, in, 4);
  out[4] = '\0';
  out[3] = '\0';  // node_id luôn 3 ký tự
}

void printRoom(const RoomPacket& p, const char* id) {
  // temp, hum, motion, door (mở rộng F04) chưa in
  Serial.printf("{\"type\":\"room\",\"node_id\":\"%s\",\"seq\":%lu,\"buzzer\":%u,\"ok_pressed\":%u}\n", id,
                static_cast<unsigned long>(p.hdr.seq), p.buzzer, p.ok_pressed);
}

void handleRx(const RxItem& item) {
  if (item.len < sizeof(PacketHeader)) return;
  PacketHeader hdr;
  std::memcpy(&hdr, item.data, sizeof(hdr));
  if (hdr.version != PROTOCOL_VERSION) {
    Serial.printf("# bo goi sai version %u (can %d)\n", hdr.version, PROTOCOL_VERSION);
    return;
  }
  char id[5];
  copyNodeId(id, hdr.node_id);

  switch (hdr.type) {
    case PKT_ROOM: {
      if (item.len != sizeof(RoomPacket)) break;
      RoomPacket p;
      std::memcpy(&p, item.data, sizeof(p));
      espnowNoteRx(id, item.mac, p.hdr.seq);
      printRoom(p, id);
      return;
    }
    case PKT_ACK: {
      if (item.len != sizeof(AckPacket)) break;
      AckPacket a;
      std::memcpy(&a, item.data, sizeof(a));
      espnowNoteRx(id, item.mac, a.hdr.seq);
      cmdOnAck(id, a.ack_seq);
      return;
    }
    default:
      Serial.printf("# goi loai %u tu %s chua ho tro\n", hdr.type, id);
      return;
  }
  Serial.printf("# goi loai %u tu %s sai kich thuoc (%u byte)\n", hdr.type, id, item.len);
}

// Đọc từng dòng lệnh từ Gateway (kết thúc bằng \n hoặc \r)
void readSerialLines() {
  while (Serial.available()) {
    const char c = static_cast<char>(Serial.read());
    if (c == '\n' || c == '\r') {
      if (g_lineOverflow) {
        Serial.println("# dong lenh qua dai, bo qua");
      } else if (g_lineLen > 0 && g_line[0] != '#') {
        g_line[g_lineLen] = '\0';
        cmdHandleLine(g_line);
      }
      g_lineLen = 0;
      g_lineOverflow = false;
    } else if (g_lineLen < CMD_LINE_MAX - 1) {
      g_line[g_lineLen++] = c;
    } else {
      g_lineOverflow = true;
    }
  }
}
}  // namespace

void setup() {
  Serial.begin(SERIAL_BAUD);
  delay(1000);
  Serial.printf("# Bridge %s khoi dong, protocol v%d\n", NODE_ID, PROTOCOL_VERSION);
  if (!espnowInit()) {
    Serial.println("# ESP-NOW loi, dung lai");
    while (true) delay(1000);
  }
  bleInit();  // sau ESP-NOW: Wi-Fi và BLE dùng chung radio (coexistence)
  Serial.println("# Lenh mau: {\"to\":\"R01\",\"method\":\"setBuzzer\",\"params\":true}");
}

void loop() {
  RxItem item;
  while (espnowPoll(item)) handleRx(item);
  bleLoop();
  readSerialLines();
  cmdTick();
  espnowPrintLogs();
  delay(2);
}
