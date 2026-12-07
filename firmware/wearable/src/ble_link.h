#pragma once
#include <stdint.h>

// Giao tiếp BLE server trên Thiết bị đeo W01 -> Bridge (CV30, T03).
// Dùng đúng UUID và struct WearablePacket / AckPacket trong firmware/common/protocol.h.

void bleInit();
void bleLoop();
bool bleIsConnected();

// Gửi WearablePacket qua BLE notify; maxRetries > 0 sẽ gửi lại đến khi nhận AckPacket hoặc hết lượt.
uint32_t bleSendEvent(uint8_t activity,
                      uint8_t fall,
                      float fallConf,
                      uint8_t battery,
                      uint8_t sos,
                      uint8_t maxRetries);
