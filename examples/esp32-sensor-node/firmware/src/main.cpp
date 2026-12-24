// ESP32 sensor node: reads a BME280 every 60 s and shows it on an SSD1306 OLED.
// Pins come from include/pins.h, generated from the spec (FW-1).
#include <Arduino.h>
#include <Wire.h>
#include <Adafruit_BME280.h>
#include <Adafruit_SSD1306.h>

#include "pins.h"

namespace {

constexpr uint8_t OLED_ADDR = 0x3C;
constexpr uint8_t BME_ADDRS[] = {0x76, 0x77};
constexpr uint32_t I2C_HZ = 100000;  // the speed the pull-ups are checked for (electronics.i2c_buses, BUS-4)
constexpr uint32_t READ_INTERVAL_MS = 60000;  // F1: every 60 s
constexpr uint32_t SELF_TEST_SHOW_MS = 4000;  // FW-4: how long the result stays on screen

Adafruit_BME280 bme;
Adafruit_SSD1306 display(128, 64, &Wire, -1, I2C_HZ, I2C_HZ);  // its own default is 400 kHz
bool have_oled = false;
bool have_bme = false;
uint32_t last_read_ms = 0;

bool i2c_present(uint8_t addr) {
  Wire.beginTransmission(addr);
  return Wire.endTransmission() == 0;
}

bool plausible(float t, float h, float p_hpa) {
  return t > -20.0f && t < 60.0f && h >= 0.0f && h <= 100.0f && p_hpa > 300.0f && p_hpa < 1100.0f;
}

void show_lines(const char* a, const char* b, const char* c, const char* d) {
  if (!have_oled) return;
  display.clearDisplay();
  display.setTextSize(1);
  display.setTextColor(SSD1306_WHITE);
  const char* lines[] = {a, b, c, d};
  for (int i = 0; i < 4; i++) {
    display.setCursor(0, i * 16);
    display.print(lines[i]);
  }
  display.display();
}

// FW-4: check every module, report on the serial port and the screen.
bool self_test() {
  Serial.println("SELF TEST");
  Serial.printf("  OLED   at 0x%02X: %s\n", OLED_ADDR, have_oled ? "ok" : "MISSING");
  Serial.printf("  BME280 at 0x76/0x77: %s\n", have_bme ? "ok" : "MISSING");
  bool reading_ok = false;
  if (have_bme) {
    float t = bme.readTemperature();
    float h = bme.readHumidity();
    float p = bme.readPressure() / 100.0f;
    reading_ok = plausible(t, h, p);
    Serial.printf("  reading: %.1f C, %.0f %%, %.0f hPa: %s\n", t, h, p, reading_ok ? "ok" : "IMPLAUSIBLE");
  }
  bool pass = have_oled && have_bme && reading_ok;
  Serial.println(pass ? "SELF TEST PASSED" : "SELF TEST FAILED: check the wiring against harness.csv");
  show_lines("SELF TEST", have_oled ? "Display  ok" : "Display  MISSING",
             have_bme ? (reading_ok ? "Sensor   ok" : "Sensor   BAD READ") : "Sensor   MISSING",
             pass ? "PASSED" : "FAILED: see wiring");
  return pass;
}

void show_reading() {
  if (!have_bme) {
    show_lines("Sensor missing", "Check the wires", "to the BME280", "");
    return;
  }
  char t[24], h[24], p[24];
  snprintf(t, sizeof t, "Temp     %.1f C", bme.readTemperature());
  snprintf(h, sizeof h, "Humidity %.0f %%", bme.readHumidity());
  snprintf(p, sizeof p, "Pressure %.0f hPa", bme.readPressure() / 100.0f);
  Serial.printf("%s | %s | %s\n", t, h, p);
  show_lines("Sensor node", t, h, p);
}

}  // namespace

void setup() {
  Serial.begin(115200);
  Wire.begin(PIN_I2C_SDA, PIN_I2C_SCL, I2C_HZ);
  have_oled = i2c_present(OLED_ADDR) && display.begin(SSD1306_SWITCHCAPVCC, OLED_ADDR);
  for (uint8_t addr : BME_ADDRS) {
    if (i2c_present(addr) && bme.begin(addr, &Wire)) {
      have_bme = true;
      break;
    }
  }
  self_test();
  delay(SELF_TEST_SHOW_MS);
  show_reading();
  last_read_ms = millis();
}

void loop() {
  if (millis() - last_read_ms >= READ_INTERVAL_MS) {
    last_read_ms = millis();
    show_reading();
  }
  delay(50);
}
