#pragma once

// Đọc cảm biến gia tốc 3 trục MPU6050 (GY-521, I2C 0x68) cho thiết bị đeo (CV16).
// Đơn vị xuất ra là g (1 g ≈ 9.80665 m/s^2), dải đo ±8 g để không bão hòa khi va đập ngã.

bool imuInit();
bool imuIsReady();
bool imuReadAccelG(float& ax, float& ay, float& az);
