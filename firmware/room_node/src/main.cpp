// Trạm báo động (Room-R01) – Người 2
// CV10, CV20, CV23, CV24: còi, LED, nút "Tôi ổn"; gửi RoomPacket qua ESP-NOW tới Bridge (nhịp 10 s);
// nhận CommandPacket (setBuzzer, setLight) từ Gateway qua Bridge và trả AckPacket.
// CV11, CV22: Wi-Fi cùng kênh với ESP-NOW (nối hotspot/router, không được thì tự phát Wi-Fi)
// và webserver xem trạng thái, tắt còi, lịch sử "Tôi ổn" ngay cả khi mất Internet (T07).

#include <Arduino.h>
#if __has_include("config.h")
#include "config.h"
#else
#error "Chua co include/config.h: copy include/config.example.h thanh config.h roi dien"
#endif
#include "espnow_link.h"
#include "event_log.h"
#include "protocol.h"
#include "station_io.h"
#include "web_server.h"
#include "wifi_setup.h"

namespace {
// Lệnh gửi lại (Bridge không nhận được ACK) có cùng seq: chỉ trả ACK lại, không thực hiện lần nữa.
// Chỉ coi là trùng trong 2 s, để khi Bridge khởi động lại (seq đếm lại từ 1) lệnh mới vẫn chạy.
constexpr uint32_t DUP_WINDOW_MS = 2000;
uint32_t g_lastCmdSeq = 0;
uint32_t g_lastCmdMs = 0;
bool g_hasCmd = false;

const char* methodName(uint8_t m) {
  switch (m) {
    case CMD_SET_BUZZER: return "setBuzzer";
    case CMD_SET_LIGHT: return "setLight";
    case CMD_SET_VALVE: return "setValve";
    default: return "?";
  }
}

void handleCommand(const CommandPacket& cmd) {
  const uint32_t now = millis();
  const bool dup = g_hasCmd && cmd.hdr.seq == g_lastCmdSeq && now - g_lastCmdMs < DUP_WINDOW_MS;

  // Trả ACK trước: Bridge chờ khoảng 300 ms
  espnowSendAck(cmd.hdr.seq);
  if (dup) {
    Serial.printf("# lenh seq=%lu da thuc hien, chi gui lai ACK\n", static_cast<unsigned long>(cmd.hdr.seq));
    return;
  }
  g_hasCmd = true;
  g_lastCmdSeq = cmd.hdr.seq;
  g_lastCmdMs = now;

  Serial.printf("# nhan lenh %s(%u) seq=%lu\n", methodName(cmd.method), cmd.param,
                static_cast<unsigned long>(cmd.hdr.seq));
  switch (cmd.method) {
    case CMD_SET_BUZZER:
      ioSetBuzzer(cmd.param != 0);
      eventAdd(cmd.param ? EV_BUZZER_ON_CMD : EV_BUZZER_OFF_CMD);
      break;
    case CMD_SET_LIGHT:
      ioSetLight(cmd.param != 0);
      eventAdd(cmd.param ? EV_LIGHT_ON_CMD : EV_LIGHT_OFF_CMD);
      break;
    default: Serial.println("# lenh khong ho tro tren tram bao dong"); return;
  }
  // Báo trạng thái mới ngay để Gateway/CoreIOT thấy buzzer đổi
  espnowSendRoom(ioBuzzerOn(), false);
}

// "Tôi ổn" từ nút thật hoặc từ web: tắt còi và gửi ok_pressed = 1 để Gateway hủy cảnh báo đang chờ
void okPressed(bool fromWeb) {
  Serial.println(fromWeb ? "# bam 'Toi on' tren web" : "# nut 'Toi on' duoc nhan");
  ioSetBuzzer(false);
  eventAdd(fromWeb ? EV_OK_WEB : EV_OK_BUTTON);
  espnowSendRoom(false, true);
}

// "Tắt còi" trên web: chỉ tắt còi tại chỗ, không gửi ok_pressed
void buzzerOffWeb() {
  Serial.println("# tat coi tren web");
  ioSetBuzzer(false);
  eventAdd(EV_BUZZER_OFF_WEB);
  espnowSendRoom(false, false);
}

// Thử nhanh bằng serial monitor của trạm: 1/0 bật/tắt còi, s gửi trạng thái
void handleSerialTest() {
  while (Serial.available()) {
    const char c = Serial.read();
    if (c == '1') { ioSetBuzzer(true); espnowSendRoom(true, false); }
    if (c == '0') { ioSetBuzzer(false); espnowSendRoom(false, false); }
    if (c == 's') { espnowSendRoom(ioBuzzerOn(), false); }
  }
}
}  // namespace

void setup() {
  ioInit();  // tắt còi ngay khi khởi động
  Serial.begin(115200);
  delay(1000);
  Serial.printf("# Tram bao dong %s khoi dong, protocol v%d%s\n", NODE_ID, PROTOCOL_VERSION,
                QUIET_MODE ? ", QUIET_MODE (coi im, chi LED)" : "");

  wifiSetup();  // phải chạy trước ESP-NOW: quyết định kênh radio
  if (!espnowInit()) {
    Serial.println("# ESP-NOW loi, dung lai");
    while (true) delay(1000);
  }
  Serial.println("# Nut D9 = 'Toi on' (tat coi + gui ok_pressed). Thu tren serial: 1/0 coi, s gui trang thai");
  webInit({okPressed, buzzerOffWeb});
  eventAdd(EV_BOOT);
  espnowSendRoom(false, false);  // gói đầu tiên: Bridge học MAC của trạm từ gói này
}

void loop() {
  CommandPacket cmd;
  while (espnowPollCommand(cmd)) handleCommand(cmd);

  if (ioButtonPressed()) okPressed(false);

  handleSerialTest();

  // Nhịp tín hiệu: gửi trạng thái nếu đã HEARTBEAT_MS không gửi gì
  if (millis() - espnowLastSentMs() >= HEARTBEAT_MS) espnowSendRoom(ioBuzzerOn(), false);

  wifiLoop();
  webLoop();
  espnowPrintLogs();
  delay(2);
}
