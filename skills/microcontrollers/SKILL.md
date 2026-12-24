---
name: microcontrollers
description: How to choose an MCU and design the circuit round it. Read at stage 2 when choosing the compute block and at stages 4a and 4c for the pin map. Covers which chip or module, assigning pins, strapping and boot pins, reset, decoupling, clocks, programming and debug access, unused pins, watchdogs, sleep and battery life.
---

# Microcontrollers: choose it, power it, pin it

## Design thinking

The MCU itself is the reliable part. What goes wrong is around it: a boot pin held low by a sensor, a reset line that picks up a motor's noise, a supply that dips when the radio transmits, no way to load new firmware once the lid is closed. So the design work is **pins, power, reset and access**.

The pin map is the contract with firmware and wiring (ELEC-1). Spend the time on it now.

## Rules

- **MCU-1. Choose by the hardest need first:** radio, then special peripherals, then pins, then memory, then price. And prefer what the firmware libraries already support.
- **MCU-2. Special pins are assigned first:** strapping, USB, flash, input-only, ADC. Ordinary signals take what's left.
- **MCU-3. No strapping pin is held at the wrong level at reset** by anything outside the chip (ELEC-6). Use one only with its reason in `interfaces.pin_notes`.
- **MCU-4. Each supply pin has its own 100 nF,** and the chip or module has at least 10 µF beside it.
- **MCU-5. Reset is clean.** Pull-up and capacitor as the datasheet says, short track, away from motors and edges.
- **MCU-6. You can always reload it.** Programming and serial pins reach a connector or test pads that stay reachable in the closed box (LAY-17).
- **MCU-7. Outputs that matter have a resistor** that holds them safe while the pin floats at boot (EE-7).
- **MCU-8. Keep 20% of the pins and memory free** (*Blueprint default*). Bring two spare pins to pads.
- **MCU-9. Every unused pin has a decision:** the datasheet's advice, or an output driven low, or a pull resistor. Not floating.
- **MCU-10. A watchdog restarts it,** and everything is safe while it restarts.
- **MCU-11. Say where the pin drives current.** At most 10 mA per pin and well under the chip's total (*Blueprint defaults*). Anything more gets a transistor.

## Which one?

A starting table. Check stock, price and datasheets live (R3).

| Need | Look at first |
|---|---|
| Wi-Fi, simple, small | ESP32-C3 module |
| Wi-Fi with display, camera, many pins, USB | ESP32-S3 module |
| Bluetooth, a year on a coin cell | nRF52 family module |
| No radio, exact timing, many odd interfaces | RP2040 or RP2350 |
| Motor control, CAN, many timers | STM32 (G4, F4) |
| One button and one LED | ATtiny or a small STM32 |
| Reliable, mains-free industrial I/O | A bought controller |

**Module or bare chip?** Module, unless you make thousands. It brings the flash, crystal, antenna, matching and radio approval.

## Assigning pins

1. List every signal with its type: digital in or out, ADC, PWM, I²C, SPI, UART, interrupt, wake-up.
2. Cross out pins used by flash, PSRAM, USB and the serial console.
3. Mark strapping pins and pins that glitch or have pull-ups at reset.
4. Place ADC signals. Then wake-up signals. Then buses. Then the rest.
5. Group each bus on neighbouring pins, on the side of the chip that faces its connector. It saves vias later.
6. Write it into `interfaces.pin_map`, with a note for each odd choice.

**Special pins by chip.** GPIO numbers. The `electronics_values` gate reads the same table.

| Chip | Strapping | Memory: never use | Input only | USB D−, D+ | Serial console TX, RX | ADC at any time |
|---|---|---|---|---|---|---|
| ESP32 | 0, 2, 5, 12, 15 | 6–11; 16–17 on WROVER modules | 34–39 | – | 1, 3 | 32–39 |
| ESP32-S2 | 0, 45, 46 | 26–32 | 46 | 19, 20 | 43, 44 | 1–10 |
| ESP32-S3 | 0, 3, 45, 46 | 26–32; 33–37 with octal PSRAM (R8 or R16 in its name) | – | 19, 20 | 43, 44 | 1–10 |
| ESP32-C3 | 2, 8, 9 | 12–17 | – | 18, 19 | 21, 20 | 0–4 |
| ESP32-C6 | 4, 5, 8, 9, 15 | 24–30 | – | 12, 13 | 16, 17 | 0–6 |
| RP2040 on a Pico | – | – | – | – | – | 26–28 |

- **ESP32:** GPIO12 high at reset can select the wrong flash voltage and stop it booting. GPIO34–39 have no internal pull-ups or pull-downs. The other ADC pins (0, 2, 4, 12–15, 25–27) are on ADC2, which can't be read while Wi-Fi is on.
- **ESP32-S3:** for the first 5 ms of power-up, keep the ADC pins **under 1.4 V or above 2.0 V**. A battery divider at 1.4–2.0 V can upset the start. GPIO1–20 can pulse for about 60 µs at power-up, so a gate or an enable there needs its resistor (MCU-7).
- **ESP32-C3:** only GPIO0–5 can wake it from deep sleep.
- **ESP32-C6:** its datasheet calls GPIO4 and 5 MTMS and MTDI.
- **Pico:** no GPIO is read at boot. The board itself uses GPIO23, 24, 25 and 29, and the radio takes some of them on a Pico W.

Check your choice: `python3 -m calc pins --mcu ESP32-S3-WROOM-1 --use GPIO4 GPIO5`. Leave `--use` out to see every special pin and the free ones.

**Any other chip:** read its strapping, memory and input-only pins in the datasheet, and write them in `electronics.mcu_pins` with the page. Until then the gate can't judge the pin map.

## The circuit round it

**Power.** Espressif asks for a 3.3 V supply good for at least 500 mA, 10 µF and an ESD diode at the entry, 0.1 µF at each supply pin, and another 10 µF at the radio's supply pins. The radio's bursts are what cause brown-out resets.

**Reset.** 10 kΩ and 1 µF on the enable pin is Espressif's usual delay. The supply must be steady before reset ends. When it rises slowly or dips (solar, worn battery), use a supervisor chip at about 3.0 V.

**Boot button.** GPIO0 with a pull-up and a button to ground. No large capacitor on it: the chip would enter download mode.

**Serial.** 499 Ω in the TX line, near the chip.

**Clock.** See [components](../components/SKILL.md#crystals-and-clocks) and the layout rules in [pcb-routing](../pcb-routing/SKILL.md#crystal-and-antenna).

**Access,** choose one:

| Way in | Parts | For |
|---|---|---|
| USB on the chip (S3, C3, RP2040) | USB-C socket, 2 × 5.1 kΩ, ESD chip | Most designs |
| USB-serial chip with auto-reset | CP2102 or CH340 and two transistors | Classic ESP32 |
| 6-pad header: 3V3, GND, TX, RX, EN, IO0 | Nothing | Small runs. **Always** add at least this |
| SWD: SWDIO, SWCLK, GND, 3V3, reset | A 5-pad header | STM32, nRF, RP2040 |

Wireless updates are a convenience. They don't replace a wired way in, because one bad update ends them.

## Sleep and battery life

The sum is in [power](../power/SKILL.md#7-how-long-will-it-run). To make it small:

1. **Sleep more.** Shorten the awake time first: connect faster, send less often, buffer readings.
2. **Switch off sensors and dividers** with a P-channel MOSFET or a load switch. A pin can feed under 10 mA directly.
3. **Look for leaks:** pull-ups on lines held low (3.3 V ÷ 10 kΩ = 0.33 mA, ten times a sleeping ESP32), LEDs, regulators, level shifters.
4. **Wake by interrupt,** not by polling.
5. **Measure.** One unexpected 1 mA empties 1000 mAh in five weeks.

## Worked example: a pin map for a fan controller

Classic ESP32 dev board. Signals: I²C display and sensor, fan PWM, fan tachometer, knob (ADC), button, status LED, spare.

| Signal | Pin | Why |
|---|---|---|
| KNOB | GPIO34 | ADC1, input only: nothing else wants it |
| TACH | GPIO35 | Input only. **No internal pull-up,** so add 10 kΩ outside |
| I2C_SDA, I2C_SCL | GPIO21, 22 | Library defaults, side by side |
| FAN_PWM | GPIO25 | No strapping, quiet at boot. 100 kΩ pull-down at the gate |
| BUTTON | GPIO27 | Can wake the chip. Internal pull-up |
| STATUS_LED | GPIO26 | Ordinary |
| Spare | GPIO32, 33 | ADC1, brought to pads |

A tempting mistake: tachometer on GPIO12, "because it's free". A fan's pull-up would hold it high at reset, and the board wouldn't boot with the fan connected.

## Record it

Write the part in `electronics.mcu_part` (ELEC-8), with its full module or board name: "ESP32-S3-WROOM-1-N16R8". The letters at the end say how much memory it has, and which pins the memory takes. For a chip that isn't in the table (these pin names only show the format):

```json
"mcu_part": "<full part number>",
"mcu_pins": {"strapping": ["PB8"], "input_only": [], "reserved": ["PA13", "PA14"],
             "source": "<datasheet number and page>"}
```

`reserved` is every pin the board or the memory already uses. A strapping pin in the pin map needs its reason in `interfaces.pin_notes`.

## Common mistakes

| Mistake | Fix |
|---|---|
| "All GPIOs are the same" | The table above |
| One 100 nF for four supply pins | One each (MCU-4) |
| Relay clicks at every reset | MCU-7 |
| Works from USB, resets on battery | Voltage dip. Bulk at the radio, shorter leads, better regulator |
| Lid closed, no way to reflash | MCU-6 |
| Analogue on ADC2 | ADC1 |

## Sources

Read directly, in December 2026: Espressif's GPIO pages (ESP-IDF, stable) and *Hardware Design Guidelines* for the ESP32, S2, S3, C3 and C6 (the pin table, supply, capacitors, reset, strapping, serial resistor, ADC and power-up notes), and Raspberry Pi's *Pico datasheet* (the pins the board uses). Your module's own datasheet wins over the table. The chip suggestions and the percentages are *Blueprint defaults*.

## Your rules

<!-- Add your own MCU rules here, e.g.
- **MCU-U1.** ESP-IDF projects only, on ESP32-C6.
-->
