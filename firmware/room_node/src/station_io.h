#pragma once
// Phần cứng tại chỗ của trạm báo động: còi D8, LED D13, nút "Tôi ổn" D9.

void ioInit();                 // đặt chân, tắt còi trước khi pinMode để không kêu lúc khởi động
void ioSetBuzzer(bool on);     // còi (QUIET_MODE: chỉ LED sáng, còi im)
void ioSetLight(bool on);      // đèn báo (LED D13), lệnh setLight
bool ioBuzzerOn();
bool ioLightOn();
bool ioButtonPressed();        // true đúng một lần cho mỗi lần nhấn (đã chống dội)
