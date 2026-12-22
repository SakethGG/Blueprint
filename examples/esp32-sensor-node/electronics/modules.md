# Modules: esp32-sensor-node

Generated from design/design_spec.json (`python -m generators.wiring_docs`). Do not edit.

| Module | Part | Qty | Supply | Listing | Pinout source |
|---|---|---|---|---|---|
| `mcu` | Espressif ESP32-DevKitC | 1 | 4.75–5.25 V | https://robu.in/product/espressif-esp32-devkitc-ve-development-board | https://docs.espressif.com/projects/esp-idf/en/v5.2.1/esp32/hw-reference/esp32/get-started-devkitc.html |
| `bme` | GY-BME280-3.3 breakout | 1 | 1.71–3.6 V | https://robu.in/?p=835813 | https://protosupplies.com/product/gy-bme280-pressure-humidity-temperature-sensor-module/ |
| `oled` | SSD1306 0.96 in I2C OLED, 4-pin | 1 | 3.3–5.0 V | https://robu.in/?p=617724 | https://electronics-lab.com/wp-content/uploads/2025/01/0.96_OLED_diplay.pdf |

## Pins used

- `mcu`: GPIO21, GPIO22, 3V3, GND
- `bme`: SDA, SCL, VIN, GND
- `oled`: SDA, SCL, VCC, GND

Wires: 8; the cutting list is `harness.csv`, the drawing `wiring_diagram.svg`.
