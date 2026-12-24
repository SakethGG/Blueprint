---
name: analog-and-sensors
description: How to measure something accurately enough. Read at stage 4a for any ADC input, voltage divider, current shunt, thermistor, load cell, microphone or op-amp, at stage 2 when a requirement states an accuracy, and at stage 4c for sampling and calibration. Covers error budgets, choosing digital against analogue sensors, dividers, filters, references, amplifiers, current sensing, sampling, and where to place sensors.
---

# Analogue and sensors: measure it properly

## Design thinking

An ADC always gives a number. The question is how wrong it is. Write the **error budget** before choosing parts: how accurate must the answer be, and where does each bit of error come from? Then spend money on the biggest item only.

And ask first whether the sensor is measuring the right thing. A ±0.2 °C sensor next to a warm regulator measures the regulator, perfectly.

## Rules

- **ANA-1. Accuracy is a requirement with a number,** and an error budget adds up to it.
- **ANA-2. Prefer a digital sensor.** Its maker has already solved the reference, the amplifier and the noise.
- **ANA-3. Measure ratios where you can.** Feed the sensor and the ADC's reference from the same voltage, and the supply's error cancels.
- **ANA-4. The source is strong enough for the ADC.** Under 10 kΩ, or with a 100 nF capacitor at the pin.
- **ANA-5. The input never exceeds the ADC's range,** at the highest input and worst tolerance, or before the ADC has power.
- **ANA-6. Filter before sampling.** An RC with its corner under a fifth of the sampling rate.
- **ANA-7. Shunts are measured at their own pads,** with two sense tracks that carry nothing else (Kelvin).
- **ANA-8. Quiet things sit away from noisy ones,** and their ground current doesn't share a path with a motor's.
- **ANA-9. A sensor sits where the quantity is** (LAY-8), and nothing of ours changes it.
- **ANA-10. Average, then calibrate.** Sixteen samples halve the noise twice. Two-point calibration removes offset and gain error. Leave a way to do it.
- **ANA-11. The firmware can tell a broken sensor from a real value.** Open and short read outside the valid range.

## The error budget

*"Show the battery's charge to ±10%."* A lithium cell between 20% and 80% only moves about 0.3 V, so ±10% is about ±50 mV on 3.7 V.

Divider 100 kΩ over 100 kΩ, ESP32-S3's ADC:

| Source | Error at the battery | |
|---|---|---|
| Two 1% resistors | ±1% of 3.7 V | ±37 mV |
| ADC, 0–2.9 V range, calibrated | ±50 mV at the pin × 2 | **±100 mV** |
| ADC, 0–1.6 V range, calibrated | ±10 mV × divider ratio of 3 | ±30 mV |
| Step size, 12 bits | under 1 mV × 3 | ±2 mV |

- With the wide range: ±137 mV worst case, about ±27% of charge. Fails.
- With a 200 kΩ over 100 kΩ divider (÷3) and the 1.6 V range: resistors 2 × (1 − ⅓) × 1% = 1.3%, 49 mV, plus 30 mV. ±79 mV still fails, but now the resistors are the largest item. With 0.1% parts (5 mV) it's ±37 mV. **Meets it.**
- Also possible: a fuel-gauge chip.

More ADC bits would have changed nothing. That's what a budget is for.

The S3 has a trap here: at power-up its ADC pins must be under 1.4 V or over 2.0 V for 5 ms. 4.2 ÷ 3 = 1.4 V is just on the edge: ÷4 is safer, or switch the divider on after boot.

## Dividers

> V_out = V_in × R2 ÷ (R1 + R2). Source resistance = R1 ∥ R2.

- Two equal 1% resistors: ±1% on the ratio. The larger the step down, the nearer it gets to ±2%.
- **Current:** 4.2 V over 200 kΩ is 21 µA, all day. On a coin cell, switch it off.
- 100 nF from the pin to ground gives the ADC its gulp of charge. Then wait 5 × R × C after switching the divider on: 50 kΩ × 100 nF × 5 = 25 ms.
- For more than 12 V in, add a Schottky clamp to the rail or a zener, and check the current through it.
- Run it: `python3 -m calc divider --vin-max 4.2 --adc-max 1.3 --r2 100000` picks R1 with both resistors at their worst tolerance.

## Filters

RC low-pass: f = 1 ÷ (2πRC).

| R | C | Corner |
|---|---|---|
| 10 kΩ | 100 nF | 159 Hz |
| 1 kΩ | 100 nF | 1.6 kHz |
| 100 Ω | 100 nF | 16 kHz |
| 10 kΩ | 10 µF | 1.6 Hz |

Put the capacitor at the ADC, not at the sensor. Mains hum (50 or 60 Hz) goes when you average over whole cycles: 100 ms covers both.

## Common sensors

| Quantity | First choice | Analogue way | Watch |
|---|---|---|---|
| Temperature, ±0.5 °C | Digital (TMP117, SHT4x, BME280) | 10 kΩ NTC | Self-heating, nearby heat |
| Temperature over 125 °C | Thermocouple + its chip | | Cold junction at the connector |
| Humidity, pressure | SHT4x, BME280 | | Needs moving air, no solder flux |
| Current, low side | Shunt + op-amp or ADC | | Lifts the load's ground |
| Current, high side | INA219 / INA226 family | | Voltage limit |
| Current over 20 A | Hall sensor chip | | Magnetic fields, offset drift |
| Weight | Load cell + HX711 | Ratio by design | Creep, temperature |
| Position | Encoder, magnetic angle chip | Potentiometer | Wear |
| Distance | Time-of-flight chip | Ultrasonic | Glass, sun, angle |
| Light | Digital lux sensor | Photodiode + op-amp | Window colour |
| Liquid level, soil | Capacitive | **Not** two bare probes on DC: they corrode in weeks | |

**NTC thermistor:** 10 kΩ at 25 °C, with a 10 kΩ 1% resistor to the ADC's reference. It changes 4.4% per °C, so a 12-bit ADC gives about 36 steps per °C there. Run it from a pin only while measuring: 3.3 V across it all the time warms it.

## Current shunts

*Example: 0–5 A.*

- Pick 50 mV at full scale: 50 mV ÷ 5 A = **10 mΩ**.
- Heat: 5² × 0.01 = 0.25 W. Fit a 1 W, 2512 part (CMP-2).
- Amplify by 50: 2.5 V at 5 A, inside a 3.3 V ADC.
- An amplifier offset of 0.5 mV is 1% of full scale, but **10% of the reading at 0.5 A**. Look at the low end.
- Low side is simple and lifts the load's ground by 50 mV. High side sees faults to ground too.

## Op-amps, the short version

- "Rail-to-rail" input **and** output for 3.3 V supplies. Even then, it stops 20–50 mV from each rail.
- Bandwidth: at least 10 × gain × the highest signal frequency.
- Offset × gain is your error at zero.
- 100 nF at its supply. Unused halves: input to ground, output to the inverting input.
- Don't drive a capacitor or a long cable without 50–100 Ω in series.

## Ground and noise

- **One solid ground plane.** Place analogue parts in one corner and keep motor and converter currents out of it by placement, not by cutting the plane ([pcb-placement](../pcb-placement/SKILL.md)).
- Cables to sensors: a twisted pair of signal and ground. Shield joined at one end for slow signals.
- Sample when the noise is absent: between PWM edges, with Wi-Fi idle.
- A quiet analogue supply is a ferrite bead and 10 µF, or its own small LDO.

## Common mistakes

| Mistake | Fix |
|---|---|
| Buying a 16-bit ADC for a 5% sensor | Budget first |
| Reading through 1 MΩ into the ADC | ANA-4 |
| 3.3 V supply used as the reference | It moves 2–3%. Use the ADC's own reference, or a ratio |
| Sensor on the same board as a charger | Its own small board, 30 mm away, slotted |
| Resistor divider from 24 V with no clamp | ANA-5 |

## Prove it

An accuracy requirement gets a proof of kind `requirement`: the table above, worst case, with its margin. Bench test: compare with a reference at both ends and the middle.

## Sources

Read directly: Espressif's ESP32-S3 guidelines (ADC error per range, 0.1 µF at the pin, the power-up limits). Formulas are standard. Sensor choices, the lithium voltage slope and the thresholds are *Blueprint defaults* or textbook values: use your cell's and sensor's own data in a proof.

## Your rules

<!-- Add your own measurement rules here, e.g.
- **ANA-U1.** All temperatures in the product are TMP117.
-->
