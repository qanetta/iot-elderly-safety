#include "imu.h"

#include <Arduino.h>
#include <Wire.h>

#if __has_include("config.h")
#include "config.h"
#endif

#ifndef PIN_I2C_SDA
#define PIN_I2C_SDA 8
#endif
#ifndef PIN_I2C_SCL
#define PIN_I2C_SCL 9
#endif

namespace {
constexpr uint8_t MPU6050_ADDR = 0x68;
constexpr uint8_t REG_SMPLRT_DIV = 0x19;
constexpr uint8_t REG_CONFIG = 0x1A;
constexpr uint8_t REG_ACCEL_CONFIG = 0x1C;
constexpr uint8_t REG_ACCEL_XOUT_H = 0x3B;
constexpr uint8_t REG_PWR_MGMT_1 = 0x6B;
constexpr uint8_t REG_WHO_AM_I = 0x75;

// Dải ±8 g -> độ nhạy 4096 LSB/g theo datasheet MPU6050
constexpr float ACCEL_LSB_PER_G = 4096.0f;
constexpr uint8_t RETRY_REINIT_ERRORS = 25;

bool g_imuReady = false;
uint8_t g_errCount = 0;

bool writeReg(uint8_t reg, uint8_t val) {
  Wire.beginTransmission(MPU6050_ADDR);
  Wire.write(reg);
  Wire.write(val);
  return Wire.endTransmission() == 0;
}

bool readRegs(uint8_t startReg, uint8_t* buf, size_t len) {
  Wire.beginTransmission(MPU6050_ADDR);
  Wire.write(startReg);
  if (Wire.endTransmission(false) != 0) {
    return false;
  }
  size_t got = Wire.requestFrom(MPU6050_ADDR, static_cast<uint8_t>(len), static_cast<uint8_t>(true));
  if (got != len) {
    return false;
  }
  for (size_t i = 0; i < len; ++i) {
    buf[i] = static_cast<uint8_t>(Wire.read());
  }
  return true;
}
}  // namespace

bool imuInit() {
  Wire.begin(PIN_I2C_SDA, PIN_I2C_SCL);
  Wire.setClock(100000);  // 100 kHz ổn định hơn khi đi dây breadboard

  uint8_t whoAmI = 0;
  if (!readRegs(REG_WHO_AM_I, &whoAmI, 1) || whoAmI == 0x00 || whoAmI == 0xFF) {
    g_imuReady = false;
    Serial.printf("# [IMU] Khong tim thay MPU6050 tai 0x%02X (SDA=%d, SCL=%d)\n",
                  MPU6050_ADDR, PIN_I2C_SDA, PIN_I2C_SCL);
    return false;
  }

  // Đánh thức cảm biến (xóa bit SLEEP, dùng xung nội giống cấu hình đã test trên board thật)
  bool ok = writeReg(REG_PWR_MGMT_1, 0x00);
  // Bật bộ lọc thông thấp DLPF ~21 Hz (phù hợp lấy mẫu 50 Hz, tránh aliasing)
  ok = ok && writeReg(REG_CONFIG, 0x04);
  // 1000 Hz / (1 + 19) = 50 Hz
  ok = ok && writeReg(REG_SMPLRT_DIV, 19);
  // Cấu hình dải ±8 g (AFS_SEL = 2 -> 0x10)
  ok = ok && writeReg(REG_ACCEL_CONFIG, 0x10);

  g_imuReady = ok;
  g_errCount = 0;
  if (ok) {
    Serial.printf("# [IMU] MPU6050 san sang (WHO_AM_I=0x%02X, ±8g, DLPF 21Hz)\n", whoAmI);
  } else {
    Serial.println("# [IMU] Loi cau hinh thanh ghi MPU6050");
  }
  return g_imuReady;
}

bool imuIsReady() {
  return g_imuReady;
}

bool imuReadAccelG(float& ax, float& ay, float& az) {
  if (!g_imuReady) {
    return false;
  }

  uint8_t raw[6] = {0};
  if (!readRegs(REG_ACCEL_XOUT_H, raw, sizeof(raw))) {
    ++g_errCount;
    if (g_errCount >= RETRY_REINIT_ERRORS) {
      Serial.println("# [IMU] Mat ket noi I2C, thu khoi tao lai MPU6050...");
      imuInit();
    }
    return false;
  }

  g_errCount = 0;
  int16_t rx = static_cast<int16_t>((raw[0] << 8) | raw[1]);
  int16_t ry = static_cast<int16_t>((raw[2] << 8) | raw[3]);
  int16_t rz = static_cast<int16_t>((raw[4] << 8) | raw[5]);

  ax = static_cast<float>(rx) / ACCEL_LSB_PER_G;
  ay = static_cast<float>(ry) / ACCEL_LSB_PER_G;
  az = static_cast<float>(rz) / ACCEL_LSB_PER_G;
  return true;
}
