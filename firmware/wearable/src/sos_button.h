#pragma once

// Xử lý nút SOS trên thiết bị đeo (CV30): chống dội và bắt buộc giữ đủ SOS_HOLD_MS (2 s).
void sosButtonInit();

// Gọi trong loop(). Trả về true đúng 1 lần khi người dùng giữ nút đủ SOS_HOLD_MS.
bool sosButtonPoll();
