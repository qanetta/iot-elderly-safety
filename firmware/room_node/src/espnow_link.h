#pragma once
// ESP-NOW của trạm báo động: gửi RoomPacket / AckPacket tới Bridge, nhận CommandPacket.
// Mọi gói gửi đi dùng chung một bộ đếm seq để Bridge đếm mất gói.

#include <stdint.h>

#include "protocol.h"

bool espnowInit();                                   // kênh WIFI_CHANNEL, peer = BRIDGE_MAC
bool espnowSendRoom(bool buzzer, bool okPressed);    // gói trạng thái
bool espnowSendAck(uint32_t ackSeq);                 // xác nhận đã nhận lệnh có seq = ackSeq
bool espnowPollCommand(CommandPacket& out);          // lấy lệnh đã nhận (gọi trong loop)
void espnowPrintLogs();                              // in log từ callback (gọi trong loop)
uint32_t espnowLastSentMs();
