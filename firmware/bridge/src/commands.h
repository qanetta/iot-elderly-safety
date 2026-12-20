#pragma once
// Lệnh từ Gateway xuống node (CV23, CV24).
// Gateway ghi một dòng JSON: {"to":"R01","method":"setBuzzer","params":true,"id":7}
// ("id" không bắt buộc; có thì Bridge trả lại trong cmd_result để Gateway trả lời RPC).
// Bridge gửi CommandPacket qua ESP-NOW, chờ AckPacket ACK_TIMEOUT_MS, gửi lại tối đa MAX_TRIES lần,
// rồi in một dòng kết quả:
//   {"type":"cmd_result","to":"R01","method":"setBuzzer","params":true,"id":7,"ok":1,"tries":1}
//   {"type":"cmd_result","to":"R01","method":"setBuzzer","params":true,"ok":0,"tries":3,"err":"no_ack"}

#include <stdint.h>

constexpr uint32_t ACK_TIMEOUT_MS = 300;
constexpr uint8_t MAX_TRIES = 3;

void cmdHandleLine(const char* line);            // một dòng JSON từ Gateway
void cmdOnAck(const char* fromNode, uint32_t ackSeq);
void cmdTick();                                  // gửi, gửi lại, hết giờ (gọi trong loop)
