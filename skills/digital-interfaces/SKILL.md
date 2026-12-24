---
name: digital-interfaces
description: How to connect digital parts to each other. Read at stage 4a for every bus, at stage 4c for its speed and addresses, and at stage 5 when signals leave the board. Covers choosing I2C, SPI, UART, USB, RS-485, CAN or 1-Wire by speed and distance, pull-up calculation, logic levels and level shifting, addresses, termination, series resistors and long cables.
---

# Digital interfaces: how parts talk

## Design thinking

On a desk with 10 cm wires, everything works. The interface is chosen for the final distance, the final noise and the final number of devices. Three questions settle most of it: **how far, how fast, how many?** Then two checks: do the voltage levels agree, and does the current have a way back beside the signal?

## Rules

- **BUS-1. Choose by distance first** (table below). I²C and SPI are for one board or one box.
- **BUS-2. Levels match both ways** (ELEC-3): V_OH(min) of the driver over V_IH(min) of the receiver, V_OL(max) under V_IL(max), and never over the receiver's absolute maximum.
- **BUS-3. No signal drives an unpowered chip.** It feeds current through the input's protection diode and half-wakes the chip. Share the supply, or isolate.
- **BUS-4. I²C pull-ups are calculated,** counting the ones already on each module.
- **BUS-5. No two devices share an address.** List them all before buying.
- **BUS-6. Each fast signal has ground beside it,** on the board and in the cable.
- **BUS-7. Long lines are terminated;** see [emc](../emc/SKILL.md) for when a line is long.
- **BUS-8. Fast outputs get a series resistor** of 22–47 Ω at the driver: clocks, SPI, addressable LEDs.
- **BUS-9. Lines have a state when nobody drives them:** pull-ups on chip selects, UART RX and open-drain lines.
- **BUS-10. TX goes to RX.** Name nets after the MCU's side, `UART1_TX_MCU`, so nobody has to guess.
- **BUS-11. Whatever leaves the box is protected** ([protection](../protection/SKILL.md)).

## Choose the interface

| Interface | Wires + ground | Speed | Distance | Devices | Use for |
|---|---|---|---|---|---|
| **I²C** | 2 | 100–400 kbit/s | 30 cm. 1 m if slow and careful | Dozens, by address | Sensors, small displays |
| **SPI** | 3 + 1 per device | 1–40 Mbit/s | 20 cm | A few | Displays, SD cards, fast ADCs |
| **UART** at 3.3 V | 2 | To 1 Mbit/s | 1–2 m at 115 200 | Two ends | GPS, modules, debug |
| **RS-485** | 2 (twisted) | To 10 Mbit/s | 1000 m at 9600 | 32 unit loads | Long lines, noise |
| **CAN** | 2 (twisted) | To 1 Mbit/s | 40 m at 1 Mbit/s, 500 m at 125 kbit/s | Dozens | Vehicles, robots |
| **1-Wire** | 1 | 16 kbit/s | 10 m or more | Many | DS18B20 thermometers |
| **USB 2.0** | 2 (pair) | 12 or 480 Mbit/s | 5 m | One host | Computers |
| **Analogue 0–3 V** | 1 | Slow | 1 m | One | Avoid over distance |
| **Wi-Fi, BLE, ESP-NOW** | 0 | | A house | | When a cable is the problem |

Distances not from a standard are *Blueprint defaults* for unshielded wire.

## I²C, by calculation

The lines are pulled up by resistors and pulled down by chips.

- **Smallest resistor:** (V − 0.4) ÷ 3 mA. At 3.3 V: **967 Ω**. At 5 V: 1.53 kΩ. Below it, chips can't pull the line low.
- **Largest resistor:** t_rise ÷ (0.8473 × C_bus). Rise time: 1000 ns at 100 kHz, 300 ns at 400 kHz.

| Bus capacitance | Largest R at 100 kHz | Largest R at 400 kHz |
|---|---|---|
| 50 pF (one board) | 23 kΩ | 7.1 kΩ |
| 100 pF (three modules, short wires) | 11.8 kΩ | 3.5 kΩ |
| 200 pF (0.5 m of cable) | 5.9 kΩ | 1.8 kΩ |
| 400 pF (the limit) | 2.95 kΩ | 0.89 kΩ: **impossible** at 3.3 V |

Estimate the capacitance: 10 pF per chip, 1 pF per cm of track or wire (*Blueprint defaults*).

**Modules bring their own.** Most breakouts have 4.7 kΩ or 10 kΩ fitted. They act in parallel. Three with 10 kΩ make 3.3 kΩ: good. **Five with 4.7 kΩ make 940 Ω: too strong.** Remove some.

- Same address twice: change the address pin, use the MCU's second bus, or a multiplexer (TCA9548A).
- Longer than 50 cm: drop to 100 kHz or less, 2.2 kΩ, SDA and SCL each twisted with ground and **not with each other**. Better: a buffer chip, or put a small MCU at the far end and use RS-485.
- A stuck bus (SDA held low after a reset) is freed by nine clock pulses. Tell the firmware agent.

## SPI

- One chip select per device, each with a 10 kΩ pull-up, so that nobody listens during boot.
- 33 Ω in SCK at the MCU, and in MOSI if the line is over 10 cm.
- Check mode (0–3) and the maximum clock **for reading** in the datasheet. It's often half that for writing.
- Many cheap display and SD modules don't release MISO. Give the SD card its own bus.

## UART

- Cross TX and RX. Share ground.
- Both ends agree on speed within 2%.
- True RS-232 (a DB9 plug) swings ±12 V. It needs a MAX3232, or it kills the pin.

## USB

- D+ and D−: a 90 Ω pair, together, equal, over solid ground ([pcb-routing](../pcb-routing/SKILL.md#usb-and-other-pairs)).
- ESD chip at the socket, with low capacitance (under 1 pF for 480 Mbit/s, under 5 pF for 12 Mbit/s: *Blueprint defaults*).
- Series resistor pads near the chip: 0 Ω to start, or 22–33 Ω as the chip's guide says.
- USB-C: both D+ pins joined, both D− pins joined, 5.1 kΩ on each CC (PSU-10).

## RS-485 and CAN

- **Terminate the two ends of the cable with 120 Ω each,** and nowhere else. One line of devices, no star.
- Stubs are short: under a tenth of the driver's rise time, as distance. For a 10 ns driver, about 20 cm.
- **Length × speed under 10⁷** (metres × bits per second): 1000 m at 9600, 87 m at 115 200, 10 m at 1 Mbit/s. A cautious rule of thumb.
- RS-485 also needs **a ground wire** and bias resistors, or a transceiver that reads an idle line as high.
- Choose a slow driver if the speed allows. It forgives long stubs and radiates less.
- Between buildings or different supplies: an isolated transceiver.

## Levels

| From | To | Do |
|---|---|---|
| 5 V output | 3.3 V input | Two resistors (1 kΩ over 2 kΩ) for slow lines, a 74LVC buffer for fast ones |
| 3.3 V output | 5 V **TTL** input (V_IH 2.0 V) | Nothing |
| 3.3 V output | 5 V **CMOS** input (V_IH 0.7 × 5 = 3.5 V) | A 74AHCT or 74HCT buffer. "It works on my desk" isn't margin |
| I²C, 3.3 V ↔ 5 V | Both ways | Two small MOSFETs with pull-ups on each side, or a PCA9306 |
| 1.8 V ↔ 3.3 V | Both ways | A translator chip with two supplies |

**Addressable LEDs** (WS2812 on 5 V) are the classic trap: they want 3.5 V, and an ESP32 gives 3.3. One 74AHCT125, a 330 Ω resistor at the first LED, and it's reliable.

## Worked example: display and three sensors on one bus

3.3 V, 400 kHz. OLED (10 kΩ fitted), BME280 (10 kΩ), light sensor (4.7 kΩ), clock chip (4.7 kΩ). 25 cm of wire each.

- **Parallel pull-ups:** 1 ÷ (2/10 + 2/4.7) = 1.6 kΩ. Over 967 Ω ✓
- **Capacitance:** 5 chips × 10 + 4 × 25 cm × 1 = 150 pF. Largest R at 400 kHz: 2.36 kΩ. 1.6 is under ✓
- **Addresses:** 0x3C, 0x76, 0x23, 0x68: all different ✓
- **Decision:** no extra resistors. Run at 400 kHz.

One more module with 4.7 kΩ would give 1.2 kΩ. Still fine. Two more: 0.95 kΩ, too low.

Run it: `python3 -m calc i2c --pullups 10000 10000 4700 4700 --devices 5 --wire-cm 100 --vdd 3.3 --speed 400`.

## Record it

Each I²C bus is one entry in `electronics.i2c_buses` (ELEC-8). The `electronics_values` gate checks the pull-ups, the capacitance and the addresses. A design without I²C writes `"i2c_buses": []`.

```json
{"id": "main", "speed_kHz": 400, "vdd_V": 3.3, "capacitance_pF": 150,
 "pullups_ohm": [10000, 10000, 4700, 4700], "sda": "I2C_SDA", "scl": "I2C_SCL",
 "devices": [{"ref": "oled", "address": "0x3C"}, {"ref": "bme", "address": "0x76"},
             {"ref": "light", "address": "0x23"}, {"ref": "clock", "address": "0x68"}]}
```

- `speed_kHz` is what the **firmware really sets**. Libraries choose for themselves: Adafruit's SSD1306 driver runs the bus at 400 kHz while it draws, unless you tell it not to.
- `pullups_ohm` lists every pull-up on **one** line, the ones on the modules too. When a listing doesn't say, leave that module out, add an assumption, and check that the bus works both ways.
- `ref` is the module's id, or the chip's reference on a custom board.

## Common mistakes

| Mistake | Fix |
|---|---|
| 2 m of I²C down a robot arm | RS-485, CAN or a second MCU |
| Pull-ups to 5 V on an ESP32's I²C | Pull up to 3.3 V |
| 120 Ω at every node | Two ends only |
| Two BME280s at 0x76 | One at 0x77 |
| Level shifter board of four MOSFETs on 10 MHz SPI | Too slow. Use a buffer |

## Sources

Read directly: TI SLVA689 (I²C limits and formulas), TI SLLA272 (RS-485 termination, stubs, length rule), Espressif's guidelines (USB resistors). CAN lengths, WS2812 and TTL levels are textbook values to confirm in the datasheets. Distances and capacitance estimates are *Blueprint defaults*.

## Your rules

<!-- Add your own interface rules here, e.g.
- **BUS-U1.** All my sensors use Qwiic (JST-SH, 3.3 V).
-->
