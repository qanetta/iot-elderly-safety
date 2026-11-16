#pragma once
// ============================================================================
// QUY ƯỚC GÓI TIN DÙNG CHUNG – thiết bị đeo, Bridge, trạm báo động (Room), Node bếp.
// Đổi bất kỳ giá trị nào ở đây: báo cả nhóm và cập nhật sổ tay TRƯỚC khi sửa.
// Bridge chuyển các struct dưới đây thành MỘT DÒNG JSON trên USB serial
// với đúng tên khóa trong comment (khớp telemetry keys trên CoreIOT).
// ============================================================================
#include <stdint.h>

#define PROTOCOL_VERSION 1

// ---- Loại gói (JSON "type") ----
enum PacketType : uint8_t {
  PKT_WEARABLE = 1,   // "wearable"
  PKT_ROOM     = 2,   // "room"
  PKT_KITCHEN  = 3,   // "kitchen"  (phần D)
  PKT_COMMAND  = 10,  // lệnh Gateway -> node
  PKT_ACK      = 11,  // xác nhận đã nhận
};

// ---- Trạng thái hoạt động (JSON "activity") ----
enum Activity : uint8_t {
  ACT_WALK = 0,  // "walk"
  ACT_SIT  = 1,  // "sit"
  ACT_LIE  = 2,  // "lie"
  ACT_FALL = 3,  // "fall"
};

// ---- Lệnh RPC xuống node ----
enum CommandMethod : uint8_t {
  CMD_SET_BUZZER = 1,  // "setBuzzer"
  CMD_SET_LIGHT  = 2,  // "setLight"
  CMD_SET_VALVE  = 3,  // "setValve" (phần D)
};

// node_id: 3 ký tự + '\0', ví dụ "W01", "R01", "B01", "K01"
typedef struct __attribute__((packed)) {
  uint8_t  version;     // PROTOCOL_VERSION
  uint8_t  type;        // PacketType
  char     node_id[4];  // "node_id"
  uint32_t seq;         // "seq" – tăng dần, dùng đếm mất gói
} PacketHeader;

typedef struct __attribute__((packed)) {
  PacketHeader hdr;
  uint8_t activity;   // "activity"
  uint8_t fall;       // "fall"       0/1
  float   fall_conf;  // "fall_conf"  0..1
  uint8_t battery;    // "battery"    % pin thật (LiPo, đo qua cầu chia áp)
  uint8_t sos;        // "sos"        0/1
} WearablePacket;

// Trạm báo động (Room-R01).
// temp, hum, motion, door là mở rộng F04: hiện tạm gửi 0, Gateway chưa đẩy lên CoreIOT.
typedef struct __attribute__((packed)) {
  PacketHeader hdr;
  float   temp;        // "temp"  °C
  float   hum;         // "hum"   %
  uint8_t motion;      // "motion"      0/1
  uint8_t door;        // "door"        0 đóng / 1 mở
  uint8_t buzzer;      // "buzzer"      0/1
  uint8_t ok_pressed;  // "ok_pressed"  0/1
} RoomPacket;

typedef struct __attribute__((packed)) {
  PacketHeader hdr;
  uint16_t gas_raw;     // "gas_raw"     giá trị ADC
  float    stove_temp;  // "stove_temp"  °C
  uint8_t  valve;       // "valve"       0/1
} KitchenPacket;

typedef struct __attribute__((packed)) {
  PacketHeader hdr;
  char    to[4];   // node đích, ví dụ "R01"
  uint8_t method;  // CommandMethod
  uint8_t param;   // 0/1
} CommandPacket;

typedef struct __attribute__((packed)) {
  PacketHeader hdr;
  uint32_t ack_seq;  // seq của gói được xác nhận
} AckPacket;

// ---- BLE: thiết bị đeo (server) -> Bridge (client) ----
#define BLE_DEVICE_NAME     "W01-Wearable"
#define BLE_SERVICE_UUID    "d7892de8-7c29-467b-aff6-7fe8cfc47a68"
#define BLE_EVENT_CHAR_UUID "df14ee1f-629a-4266-a202-5dfd51dc3007"  // notify: WearablePacket
#define BLE_ACK_CHAR_UUID   "99e26875-b9ab-4a01-831d-ee6b4c21e7dc"  // write:  AckPacket
