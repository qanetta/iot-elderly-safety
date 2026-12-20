#include "espnow_link.h"

#include <Arduino.h>
#include <WiFi.h>
#include <esp_idf_version.h>
#include <esp_now.h>
#include <esp_wifi.h>
#include <cstring>

#include "config.h"

namespace {
constexpr int MAX_NODES = 4;  // R01, sau này K01 (phần D)

struct Node {
  bool used;
  char id[4];
  uint8_t mac[6];
  bool hasSeq;
  uint32_t lastSeq;
  uint32_t received;
  uint32_t lost;
};

Node g_nodes[MAX_NODES] = {};
QueueHandle_t g_rxQueue = nullptr;

volatile uint32_t g_sendFail = 0;
volatile uint32_t g_sendFailLogged = 0;
volatile uint32_t g_rxDropped = 0;
volatile uint32_t g_rxDroppedLogged = 0;

Node* findNode(const char* id) {
  for (auto& n : g_nodes) {
    if (n.used && std::strncmp(n.id, id, sizeof(n.id)) == 0) return &n;
  }
  return nullptr;
}

void printMac(const char* label, const uint8_t mac[6]) {
  Serial.printf("%s%02X:%02X:%02X:%02X:%02X:%02X\n", label, mac[0], mac[1], mac[2], mac[3], mac[4], mac[5]);
}

bool addPeer(const uint8_t mac[6]) {
  if (esp_now_is_peer_exist(mac)) return true;
  esp_now_peer_info_t peer = {};
  std::memcpy(peer.peer_addr, mac, 6);
  peer.channel = WIFI_CHANNEL;
  peer.ifidx = WIFI_IF_STA;
  peer.encrypt = false;
  return esp_now_add_peer(&peer) == ESP_OK;
}

// ---- Callback: chạy trong task Wi-Fi, chỉ copy vào hàng đợi ----
#if ESP_IDF_VERSION >= ESP_IDF_VERSION_VAL(5, 0, 0)
void onRecv(const esp_now_recv_info_t* info, const uint8_t* data, int len) {
  const uint8_t* mac = info->src_addr;
#else
void onRecv(const uint8_t* mac, const uint8_t* data, int len) {
#endif
  if (len <= 0 || len > static_cast<int>(RX_MAX_LEN)) return;
  RxItem item;
  std::memcpy(item.mac, mac, 6);
  item.len = static_cast<uint8_t>(len);
  std::memcpy(item.data, data, len);
  if (xQueueSend(g_rxQueue, &item, 0) != pdTRUE) g_rxDropped = g_rxDropped + 1;
}

#if ESP_IDF_VERSION >= ESP_IDF_VERSION_VAL(5, 5, 0)
void onSent(const esp_now_send_info_t* /*info*/, esp_now_send_status_t status) {
#else
void onSent(const uint8_t* /*mac*/, esp_now_send_status_t status) {
#endif
  if (status != ESP_NOW_SEND_SUCCESS) g_sendFail = g_sendFail + 1;
}
}  // namespace

bool espnowInit() {
  // Bridge không nối router, chỉ cần STA và đúng kênh với trạm báo động
  WiFi.mode(WIFI_STA);
  WiFi.disconnect();
  esp_wifi_set_channel(WIFI_CHANNEL, WIFI_SECOND_CHAN_NONE);
  Serial.printf("# MAC cua Bridge (dien vao BRIDGE_MAC cua tram bao dong): %s, kenh %d\n",
                WiFi.macAddress().c_str(), WIFI_CHANNEL);

  g_rxQueue = xQueueCreate(16, sizeof(RxItem));
  if (esp_now_init() != ESP_OK) {
    Serial.println("# loi: esp_now_init that bai");
    return false;
  }
  esp_now_register_recv_cb(onRecv);
  esp_now_register_send_cb(onSent);
  return true;
}

bool espnowPoll(RxItem& out) {
  return g_rxQueue != nullptr && xQueueReceive(g_rxQueue, &out, 0) == pdTRUE;
}

void espnowNoteRx(const char* nodeId, const uint8_t mac[6], uint32_t seq) {
  Node* n = findNode(nodeId);
  if (n == nullptr) {
    for (auto& slot : g_nodes) {
      if (!slot.used) {
        slot = {};
        slot.used = true;
        std::strncpy(slot.id, nodeId, sizeof(slot.id) - 1);
        n = &slot;
        break;
      }
    }
    if (n == nullptr) {
      Serial.printf("# bang node day, bo qua %s\n", nodeId);
      return;
    }
    std::memcpy(n->mac, mac, 6);
    Serial.printf("# hoc duoc node %s, ", nodeId);
    printMac("MAC ", mac);
    if (!addPeer(mac)) Serial.println("# loi: esp_now_add_peer");
  } else if (std::memcmp(n->mac, mac, 6) != 0) {
    // Cùng node_id nhưng đổi board: thay peer
    esp_now_del_peer(n->mac);
    std::memcpy(n->mac, mac, 6);
    printMac("# node doi MAC, MAC moi ", mac);
    if (!addPeer(mac)) Serial.println("# loi: esp_now_add_peer");
    n->hasSeq = false;
  }

  // Đếm mất gói theo seq (mọi gói của node dùng chung một bộ đếm)
  if (n->hasSeq) {
    if (seq > n->lastSeq + 1) {
      const uint32_t gap = seq - n->lastSeq - 1;
      n->lost += gap;
      Serial.printf("# %s mat %lu goi (seq %lu..%lu), tong mat %lu/%lu\n", nodeId,
                    static_cast<unsigned long>(gap), static_cast<unsigned long>(n->lastSeq + 1),
                    static_cast<unsigned long>(seq - 1), static_cast<unsigned long>(n->lost),
                    static_cast<unsigned long>(n->received + n->lost + 1));
    } else if (seq <= n->lastSeq) {
      Serial.printf("# %s vua khoi dong lai (seq %lu -> %lu)\n", nodeId,
                    static_cast<unsigned long>(n->lastSeq), static_cast<unsigned long>(seq));
    }
  }
  n->lastSeq = seq;
  n->hasSeq = true;
  n->received++;
}

bool espnowKnowsNode(const char* nodeId) { return findNode(nodeId) != nullptr; }

bool espnowSendToNode(const char* nodeId, const void* data, size_t len) {
  Node* n = findNode(nodeId);
  if (n == nullptr) return false;
  const esp_err_t r = esp_now_send(n->mac, static_cast<const uint8_t*>(data), len);
  if (r != ESP_OK) {
    Serial.printf("# loi esp_now_send toi %s: %d\n", nodeId, r);
    return false;
  }
  return true;
}

void espnowPrintLogs() {
  if (g_sendFail != g_sendFailLogged) {
    g_sendFailLogged = g_sendFail;
    Serial.printf("# gui ESP-NOW that bai o tang MAC (tong %lu lan)\n", static_cast<unsigned long>(g_sendFailLogged));
  }
  if (g_rxDropped != g_rxDroppedLogged) {
    g_rxDroppedLogged = g_rxDropped;
    Serial.printf("# hang doi nhan day, da bo %lu goi\n", static_cast<unsigned long>(g_rxDroppedLogged));
  }
}
