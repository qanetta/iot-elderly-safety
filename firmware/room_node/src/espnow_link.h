#pragma once
// ESP-NOW của trạm báo động: gửi RoomPacket / AckPacket tới Bridge, nhận CommandPacket.
// Mọi gói gửi đi dùng chung một bộ đếm seq để Bridge đếm mất gói.

#include <stdint.h>

#include "protocol.h"

struct EspnowStats {
  uint32_t sentOk;    // gói Bridge đã nhận (ACK tầng MAC của ESP-NOW)
  uint32_t sentFail;  // gói gửi thất bại
  uint32_t lastOkMs;  // millis() lần cuối Bridge nhận được, 0 nếu chưa lần nào
};

bool espnowInit();                                   // gọi SAU wifiSetup(); peer = BRIDGE_MAC
bool espnowSendRoom(bool buzzer, bool okPressed);    // gói trạng thái
bool espnowSendAck(uint32_t ackSeq);                 // xác nhận đã nhận lệnh có seq = ackSeq
bool espnowPollCommand(CommandPacket& out);          // lấy lệnh đã nhận (gọi trong loop)
void espnowPrintLogs();                              // in log từ callback (gọi trong loop)
uint32_t espnowLastSentMs();
EspnowStats espnowStats();
