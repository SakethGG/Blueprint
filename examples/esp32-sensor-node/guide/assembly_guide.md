<!-- Generated from design/design_spec.json by `python -m generators.guide_docs`. Do not edit. -->

# Assembly guide: esp32-sensor-node

A USB-powered desk sensor that shows temperature, humidity and pressure on a small screen.

18 steps, about 85 minutes. Each step is one thing to do; the picture shows the build after it.

## What you need

| Part | Qty | BOM ref |
|---|---|---|
| Espressif ESP32-DevKitC | 1 | MCU |
| GY-BME280-3.3 breakout | 1 | SENSOR |
| SSD1306 0.96 in I2C OLED, 4-pin | 1 | DISPLAY |
| Dupont female-female jumpers, 10 cm | 1 pack of 40 | WIRES |
| PLA filament 1.75 mm, 1 kg spool | 1 | PLA |
| M3 heat-set inserts | 1 pack of 100 | INSERTS |
| M3x8 socket head screws, SS304 | 1 pack of 25 | M3SCREW |
| M2x4 self-tapping screws | 1 pack of 200 | M2SCREW |

Tools: soldering iron, wire stripper, small Phillips screwdriver, 2.5 mm hex key, USB data cable, computer, USB phone charger.

## Safety

> **⚠ Hot: a soldering iron is around 300 °C. Hold the part, never the tip, and put the iron back in its stand.**

> **⚠ Pinch point: keep fingers clear when the parts close.**

## Steps

### Step 1: Print the two case parts

![Step 1](renders/S1.png)

Print case_bottom and case_top with the settings in mechanical/print_settings.md. Let them cool on the bed before you take them off.

**Parts:**

- 1 × PLA filament 1.75 mm, 1 kg spool (PLA)

### Step 2: Press in the four heat-set inserts

![Step 2](renders/S2.png)

Rest an insert on each corner boss and press it in with the iron until it sits flush. Let it cool for a minute.

**Parts:**

- 4 × M3 heat-set inserts (INSERTS)

**Tools:**

- soldering iron

> **⚠ Hot: a soldering iron is around 300 °C. Hold the part, never the tip, and put the iron back in its stand.**

### Step 3: Solder the header to the BME280

![Step 3](renders/S3.png)

Push the 6-pin header through the sensor board from below, long pins down, and solder all six pins on top.

**Parts:**

- 1 × GY-BME280-3.3 breakout (SENSOR)

**Tools:**

- soldering iron

> **⚠ Hot: a soldering iron is around 300 °C. Hold the part, never the tip, and put the iron back in its stand.**

### Step 4: Solder the display's wires to the BME280

![Step 4](renders/S3b.png)

Cut one plug off a blue, a yellow, a red and a black jumper and bare 3 mm of wire. Solder each to the top of its pin: blue SDA, yellow SCL, red VIN, black GND.

**Parts:**

- 4 × Dupont female-female jumpers, 10 cm (WIRES)

**Tools:**

- soldering iron
- wire stripper

> **⚠ Hot: a soldering iron is around 300 °C. Hold the part, never the tip, and put the iron back in its stand.**

### Step 5: Screw the BME280 onto its post

![Step 5](renders/S4.png)

Lay the sensor on its post by the vents, pins down, and fix it with one M2x4 screw.

**Parts:**

- 1 × M2x4 self-tapping screws (M2SCREW)

**Tools:**

- small Phillips screwdriver

### Step 6: Fix the display into the lid

![Step 6](renders/S5.png)

Lay the display face down on the lid's standoffs, glass in the window, and fix it with four M2x4 screws.

**Parts:**

- 1 × SSD1306 0.96 in I2C OLED, 4-pin (DISPLAY)
- 4 × M2x4 self-tapping screws (M2SCREW)

**Tools:**

- small Phillips screwdriver

### Step 7: Connect wire W1 (I2C_SDA)

![Step 7](renders/S6.png)

Plug a blue jumper onto the dev board's GPIO21 pin and its other end onto the BME280's SDA pin.

**Parts:**

- 1 × Dupont female-female jumpers, 10 cm (WIRES)

**Wires:**

- W1: mcu:GPIO21 → bme:SDA, blue wire, I2C_SDA

### Step 8: Connect wire W2 (I2C_SDA)

![Step 8](renders/S7.png)

Plug the loose end of the blue wire on the BME280's SDA pin onto the display's SDA pin.

**Wires:**

- W2: bme:SDA → oled:SDA, blue wire, I2C_SDA; soldered at bme:SDA

### Step 9: Connect wire W3 (I2C_SCL)

![Step 9](renders/S8.png)

Plug a yellow jumper onto the dev board's GPIO22 pin and its other end onto the BME280's SCL pin.

**Parts:**

- 1 × Dupont female-female jumpers, 10 cm (WIRES)

**Wires:**

- W3: mcu:GPIO22 → bme:SCL, yellow wire, I2C_SCL

### Step 10: Connect wire W4 (I2C_SCL)

![Step 10](renders/S9.png)

Plug the loose end of the yellow wire on the BME280's SCL pin onto the display's SCL pin.

**Wires:**

- W4: bme:SCL → oled:SCL, yellow wire, I2C_SCL; soldered at bme:SCL

### Step 11: Connect wire W5 (3V3)

![Step 11](renders/S10.png)

Plug a red jumper onto the dev board's 3V3 pin and its other end onto the BME280's VIN pin.

**Parts:**

- 1 × Dupont female-female jumpers, 10 cm (WIRES)

**Wires:**

- W5: mcu:3V3 → bme:VIN, red wire, 3V3

### Step 12: Connect wire W6 (3V3)

![Step 12](renders/S11.png)

Plug the loose end of the red wire on the BME280's VIN pin onto the display's VCC pin.

**Wires:**

- W6: bme:VIN → oled:VCC, red wire, 3V3; soldered at bme:VIN

### Step 13: Connect wire W7 (GND)

![Step 13](renders/S12.png)

Plug a black jumper onto the dev board's GND pin and its other end onto the BME280's GND pin.

**Parts:**

- 1 × Dupont female-female jumpers, 10 cm (WIRES)

**Wires:**

- W7: mcu:GND → bme:GND, black wire, GND

### Step 14: Connect wire W8 (GND)

![Step 14](renders/S13.png)

Plug the loose end of the black wire on the BME280's GND pin onto the display's GND pin.

**Wires:**

- W8: bme:GND → oled:GND, black wire, GND; soldered at bme:GND

### Step 15: Lay the dev board on its supports

![Step 15](renders/S14.png)

Slide the USB end into the slot in the left wall, then lower the board onto both supports with its wires hanging below.

**Parts:**

- 1 × Espressif ESP32-DevKitC (MCU)

### Step 16: Close the lid

![Step 16](renders/S15.png)

Fold the lid over, tuck the wires in, and fix it with four M3x8 screws into the inserts.

**Parts:**

- 4 × M3x8 socket head screws, SS304 (M3SCREW)

**Tools:**

- 2.5 mm hex key

> **⚠ Pinch point: keep fingers clear when the parts close.**

### Step 17: Flash the firmware

![Step 17](renders/S16.png)

Plug a USB cable into the board through the slot and run pio run -t upload, as FLASHING.md says.

**Tools:**

- USB data cable
- computer

### Step 18: Check the self-test

![Step 18](renders/S17.png)

Watch the screen for four seconds after power-on: it should say PASSED, then show the readings.

**Tools:**

- USB phone charger

## Troubleshooting

| Problem | What to do |
|---|---|
| The screen stays dark | Check W6 and W8 (power and ground to the display), and that the USB cable carries data, not only power. |
| Self-test: Sensor MISSING | Check W1, W3, W5 and W7 at the BME280; swap SDA and SCL if they're crossed. |
| Self-test: Display MISSING | Check W2, W4, W6 and W8 at the display. |
| The upload doesn't start | Hold the board's BOOT button until it starts; install the CP210x driver (FLASHING.md). |
| An insert went in crooked | Reheat it with the iron and straighten it before the plastic cools. |
| The temperature reads a few degrees high | The dev board warms the case. Let it run for 15 minutes; see Known limitations. |
