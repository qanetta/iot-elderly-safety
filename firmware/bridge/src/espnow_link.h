#pragma once
// ESP-NOW của Bridge: nhận gói từ các node, học MAC của node theo node_id, gửi gói tới node.

#include <stddef.h>
#include <stdint.h>

#include "protocol.h"

constexpr size_t RX_MAX_LEN = 64;  // đủ cho mọi struct trong protocol.h

struct RxItem {
  uint8_t mac[6];
  uint8_t len;
  uint8_t data[RX_MAX_LEN];
};

bool espnowInit();                       // kênh WIFI_CHANNEL, in MAC của Bridge
bool espnowPoll(RxItem& out);            // lấy gói đã nhận (gọi trong loop)

// Ghi nhận gói hợp lệ từ một node: học/cập nhật MAC (thêm peer), đếm mất gói theo seq.
void espnowNoteRx(const char* nodeId, const uint8_t mac[6], uint32_t seq);

bool espnowSendToNode(const char* nodeId, const void* data, size_t len);  // false nếu chưa biết MAC
bool espnowKnowsNode(const char* nodeId);
void espnowPrintLogs();                  // in log từ callback (gọi trong loop)
