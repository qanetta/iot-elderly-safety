#pragma once
// BLE của Bridge (CV31): Bridge là BLE CLIENT, thiết bị đeo W01 là server (firmware/wearable/src/ble_link.cpp).
//   - Quét tìm thiết bị quảng bá BLE_SERVICE_UUID, kết nối, đăng ký notify trên BLE_EVENT_CHAR_UUID.
//   - Mỗi WearablePacket nhận được: ghi AckPacket (ack_seq = seq của gói) vào BLE_ACK_CHAR_UUID,
//     rồi in MỘT DÒNG JSON {"type":"wearable",...} lên serial cho Gateway.
//   - Thiết bị đeo gửi lại gói cùng seq khi chưa nhận ACK: Bridge ACK lại nhưng không in trùng.
//   - Mất kết nối thì tự quét và nối lại. Chạy song song với ESP-NOW (radio dùng chung, có coexistence).
// UUID và struct lấy từ firmware/common/protocol.h.

void bleInit();
void bleLoop();  // gọi trong loop(): quét/kết nối, xử lý gói đã nhận, gửi ACK, in log
