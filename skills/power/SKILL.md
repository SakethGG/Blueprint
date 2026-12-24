---
name: power
description: How to power a device. Read at stage 2 for the power budget and power tree, and at stage 4a before choosing any regulator, battery, charger or USB-C input. Covers sources and what they really deliver, adding up each rail, linear against switching regulators, dissipation and junction temperature, inductors and capacitors for converters, lithium charging and protection, battery life, sequencing and bulk capacitance.
---

# Power: from the plug or battery to each rail

## Design thinking

Most "random" faults are power faults: resets when Wi-Fi starts, sensors that drift when a motor runs, a board that works on the bench supply and not on the battery. The supply is right when each load sees its voltage, within limits, **during the worst millisecond of its life**.

Draw the power tree first: source, protection, converters, rails, loads. Put a current on every branch. Everything in this skill hangs on that drawing.

## Rules

- **PSU-1. Size for the total peak plus 30%** on every rail (ELEC-2). For motors, peak means stall.
- **PSU-2. Heat decides between linear and switching.** A linear regulator burns (V_in − V_out) × I. Over 0.3 W in a small SOT-23 type package, use a switching converter or a bigger package.
- **PSU-3. Check dropout at the lowest input.** At the end of the battery's charge, V_in − dropout must still be above the rail's minimum. A buck needs headroom too: its lowest input stays over V_out ÷ 0.9. A boost's highest input stays under its output, or the output follows it up.
- **PSU-4. Capacitors as the datasheet says,** counted at their **effective** value under voltage ([components](../components/SKILL.md#capacitors)). Too little capacitance makes regulators oscillate.
- **PSU-5. The inductor saturates above the peak.** I_sat is at least 1.3 × the peak inductor current, at temperature. I_rms is at least the load current.
- **PSU-6. Noisy loads branch off at the entry point.** Motors, LED strips and amplifiers get their own path from the source, not a tap after the MCU's regulator.
- **PSU-7. Bulk at the entry and where current jumps.** At least 10 µF where power enters, 10 µF beside a radio, 100 µF or more beside each motor driver.
- **PSU-8. Two supplies never fight.** Wherever USB and a battery, or two modules' regulators, can feed one rail, there's a diode, an ideal diode or a power-path chip between them.
- **PSU-9. Lithium cells have a charger, protection and a cut-off** (R10): charger chip for that chemistry, protection against over-charge, over-discharge and short circuit, and firmware that stops at 3.3 V, before the protection has to.
- **PSU-10. A USB-C input asks for its power.** Two separate 5.1 kΩ resistors, one from CC1 and one from CC2 to ground. Without them, a C-to-C cable gives nothing.
- **PSU-11. Defined start-up.** Every enable pin is tied to something. If the order of rails matters, a chip or an RC sets it, not luck.
- **PSU-12. Standby current is designed.** On a battery, add up the quiescent current of everything that never switches off.
- **PSU-13. Check the rating at the highest input.** A part's absolute maximum is at least 1.25 × the most its source can give (PROOF-2). On USB, design for 5.5 V, so 6.9 V or more. On one lithium cell, 4.2 V, so 5.3 V.
- **PSU-14. The cell sets the charge current:** at most half its capacity in an hour (0.5 C), unless its datasheet allows more. Ready-made charger boards come set to 1 A: change their resistor for a cell under 2000 mAh.

## 1. What sources really deliver

| Source | Voltage to design for | Current | Remember |
|---|---|---|---|
| USB 2.0 port | 4.4–5.25 V at your board, after the cable | 500 mA | 100 mA before the host agrees |
| USB 3 port | same | 900 mA | |
| USB-C, 1.5 A or 3 A | same | What CC says (below) | 5 V × 3 A is the most without negotiation |
| USB-C with Power Delivery | 5, 9, 15 or 20 V | Up to 3–5 A | Needs a sink controller chip. Design the input for the highest voltage it can ask for |
| Li-ion or LiPo cell | 3.0–4.2 V, 3.7 nominal | From its datasheet, often 1–2 × capacity | Never charge below 0 °C |
| Two Li-ion in series | 6.0–8.4 V | same | Needs balancing |
| LiFePO₄ cell | 2.5–3.65 V, 3.2 nominal | High | Its own charger. A Li-ion charger overcharges it |
| Alkaline AA | 0.9–1.6 V | Under 500 mA | Its resistance rises as it empties |
| NiMH AA | 1.0–1.4 V, 1.2 nominal | Several amps | Self-discharges |
| 12 V adapter | 11.4–12.6 V regulated, far more unregulated | On the label | Spikes when hot-plugged |

**Reading a USB-C source.** The source pulls CC up, and your 5.1 kΩ pulls it down. With a 56 kΩ pull-up to 5 V you see 0.42 V: default current. With 22 kΩ, 0.94 V: 1.5 A. With 10 kΩ, 1.69 V: 3 A. If the device needs more than 500 mA, wire CC1 and CC2 to ADC pins, or use a CC chip, and hold back until you've read it.

**USB limits the capacitance you may hang on its 5 V to about 10 µF.** Larger bulk goes behind a load switch with a slow turn-on, or the port may shut down at plug-in.

## 2. Add up each rail

Work from the loads back to the source, one rail at a time.

1. **List each load with two currents:** its peak, from its datasheet's limits, and its average over a typical minute. A motor's peak is its stall current. A radio's is its transmit burst.
2. **Add the peaks as if they all came at once** (PROOF-5). The source gives 1.3 × that (ELEC-2).
3. **Carry it through the converter.** A linear regulator draws the current it gives. A switching one draws V_out × I_out ÷ (efficiency × V_in), at its lowest input: 300 mA at 5 V takes 570 mA from an empty cell. Either way, that's a load on the rail above. So is a battery charger, at its charge current. Name the load after the part's id or the rail it feeds, and the `electronics_values` gate adds it up again with the part you chose.
4. **Peaks** set ratings, wires and dips. **Averages** set heat and battery life.

*Example.* A 12 V adapter, a pump on 12 V, and a buck converter (85%) that makes 3.3 V.

| Rail | Loads, peak / average | Together | The source must give |
|---|---|---|---|
| 3.3 V | ESP32 350 / 100, sensor 1, LED 39 / 19 mA | 390 / 120 mA | 507 mA |
| 12 V | Pump 1500 (stalled) / 300, the buck 133 / 41 mA | 1633 / 341 mA | 2.13 A: a 2 A adapter fails, a 3 A one passes |

Run it, once per rail:

- The lower rail, and what it asks of the one above: `python3 -m calc rail --loads esp32=350/100 sensor=1 led=39/19 --rail-V 3.3 --from-V 11.4 --efficiency 0.85`
- The rail above, with its proof: `python3 -m calc rail --capacity 3000 --loads pump=1500/300 buck=133/41 --proof P-ELEC-2 --decision "architecture.power_budget#12V"`

The totals go in `architecture.power_budget`, which the `power_budget` gate adds up again, and each rail's proof in `proofs.2`.

## 3. Choose the converter

| | Linear (LDO) | Buck (down) | Boost (up) | Buck-boost |
|---|---|---|---|---|
| Use when | Small drop, small current, low noise | Large drop or over 300 mA | One cell to 5 V or 12 V | One cell to 3.3 V at its full range |
| Efficiency | V_out ÷ V_in | 85–95% | 80–92% | 80–92% |
| Noise | Low | Switching ripple | More, on both sides | More |
| Parts | 2 capacitors | + inductor, resistors | + inductor, often a diode | + inductor |
| Off means off? | Yes | Yes | **No**: input leaks through to the output unless the chip blocks it | Usually |

- **One lithium cell to 3.3 V:** an LDO with under 250 mV dropout works down to about 3.55 V, which leaves some of the charge unused. A buck-boost uses all of it but costs more, makes noise and draws standby current. For most Wi-Fi gadgets the LDO wins.
- **Analogue rail:** buck to a little above, then an LDO.
- Converters with the inductor inside cost more and remove most of the layout risk. Good for a first board.

## 4. Heat in a linear regulator

> T_junction = T_ambient + (V_in − V_out) × I × θ_JA

*Example.* AP2112K-3.3, a 600 mA part, 5 V in, 300 mA, on a 40 °C day.

- Power: 1.7 × 0.3 = 0.51 W.
- In SOT-25, θJA is 184 °C/W: 40 + 94 = **134 °C**. PROOF-2 allows 125 (its maximum of 150, less 25). **Fails, at half its rated current.**
- The most it may carry there: (125 − 40) ÷ 184 ÷ 1.7 = **270 mA**.
- In SOT89-5, 120 °C/W: 101 °C. Passes.
- From a full cell at 4.2 V: 0.9 V × 0.3 = 0.27 W, 90 °C. Passes.
- **Now the input rating.** Its absolute maximum is 6.5 V. On USB that's 6.5 ÷ 5.5 = 1.18, under PROOF-2's 1.25: **fails in any package** (PSU-13). On a cell, 6.5 ÷ 4.2 = 1.55: passes. So it's a good battery regulator and the wrong one for a board fed straight from USB.

The number on the front of a datasheet is what the silicon can carry. The package decides what **you** can carry.

Short peaks matter less: a Wi-Fi burst lasts milliseconds, and the package averages it. Use average current for heat, peak current for dropout and voltage dip.

Run it: `python3 -m calc ldo --vin-min 3.6 --vin-max 4.2 --vin-abs-max 6.5 --vout 3.3 --dropout 0.25 --load 0.3 --theta-ja 184`. It checks the heat, PSU-3 and PSU-13, and says how much the part may carry. With `--proof P-ELEC-3` (the spec's next free number) and `--decision "electronics.regulators#u2"` it prints the proof records.

## 5. A buck converter, by calculation

Formulas from TI's SLVA477. *Example: 12 V to 5 V, 2 A, 500 kHz.*

| Step | Formula | Result |
|---|---|---|
| Ripple current | 20–40% of the load; take 30% | 0.6 A |
| Inductor | L = V_out (V_in − V_out) ÷ (ΔI × f × V_in) | 9.7 → 10 µH |
| Real ripple | (V_in − V_out) × D ÷ (f × L), D = V_out ÷ V_in | 0.58 A |
| Peak current | I_out + ΔI ÷ 2 | 2.3 A |
| Inductor's I_sat | ≥ 1.3 × peak (PSU-5) | ≥ 3.0 A |
| Output capacitor for 10 mV ripple | ΔI ÷ (8 × f × ΔV) | 15 µF **effective**: fit 2 × 22 µF |
| Input capacitor's ripple current | I_out × √(D(1 − D)) | 1.0 A rms: 10 µF ceramic plus 100 nF |
| Loss at 90% efficiency | P_out × (1/η − 1) | 1.1 W: about 17 cm² of board to lose it |

Run it: `python3 -m calc buck --vin 12 --vout 5 --load 2 --freq 500 --isat 3.5`. Then its chip's temperature, with the package's θ<sub>JA</sub>: `python3 -m calc junction --vout 5 --load 2 --efficiency 0.9 --theta-ja 45`. The second one works for a boost or a buck-boost too.

- The **input capacitor** is the most important part on the board. Its place is in [pcb-routing](../pcb-routing/SKILL.md#the-buck-converter).
- Feedback divider: its current is at least 100 × the feedback pin's bias current. 10–100 kΩ total is usual.
- If the datasheet names an inductor and capacitors, use those values. An internally compensated converter is only stable near them.
- Ripple and saturation need a proof with SPICE and a hand check (PROOF-1, PROOF-3).

## 6. Lithium batteries

**The charge current is the smallest of three:**

1. **What the cell may take** (PSU-14). Half its capacity in an hour: 500 mA for 1000 mAh. Charger makers call twice that normal, so when the cell's datasheet gives a limit, use that.
2. **What the source has left.** A USB 2.0 port gives 500 mA, and the running device takes its share first.
3. **What the package can shed.** A linear charger burns (V_in − V_cell) × I. It's hottest on an empty cell, with the input at its highest.

A full charge then takes about capacity ÷ current, plus an hour for the last stretch at a falling current.

| Charger | The resistor that sets it | Full current from | Its limits | θJA |
|---|---|---|---|---|
| MCP73831, to 500 mA | 1000 V ÷ R: 2 kΩ gives 500 mA, 5 kΩ 200, 10 kΩ 100 | 2.7 V | 7 V in, 125 °C. Slows down from about 80 °C | SOT-23-5: 230 °C/W, or 130 with a large copper area. DFN: 76 |
| TP4056, to 1 A, on most ready-made boards | About 1100 V ÷ R: 1.1 kΩ gives 1000 mA, 2 kΩ 580, 3 kΩ 400, 5 kΩ 250, 10 kΩ 130 | 2.8 V | 8 V in, 145 °C. Slows down from about 140 °C | Not in its datasheet |

*Example.* An MCP73831 and a 2000 mAh cell, from USB at up to 5.5 V, on a 40 °C day. The cell may take 1 A and the chip gives 500 mA, but there it burns 2.8 V × 0.5 A = 1.4 W. PROOF-2 lets its junction reach 125 − 25 = 100 °C, so the package decides:

| Package | The most it may charge at | A full charge |
|---|---|---|
| SOT-23-5, little copper | 93 mA | 22 hours |
| SOT-23-5, large copper area | 165 mA | 13 hours |
| DFN | 282 mA | 8 hours |

Set it higher and nothing burns: the chip slows itself down. But the charge takes longer than you promised, and the case gets hot. For a fast charge, use a switching charger.

Run it: `python3 -m calc charger --charge 0.15 --cell-mAh 2000 --theta-ja 130 --vin-min 4.4 --dropout 0.2 --vin-abs-max 7 --need-h 15`.

- **A ready-made board at 1 A** charges a 1000 mAh cell twice too fast: `python3 -m calc charger --charge 1 --cell-mAh 1000 --cell-min 2.8`. Its resistor is the 1.1 or 1.2 kΩ one on the chip's PROG pin. At 1 A the board also makes up to 2.7 W, so keep it clear of the cell and of printed walls (LAY-9).
- **Load sharing.** If the device runs while it charges, the charger can't tell the load from the cell, and may never finish. Use a charger with a power path, or a P-channel MOSFET and a diode that feed the load from USB directly.
- **Protection:** use a cell with a protection board fitted, and check the voltage and polarity of its connector. JST-PH battery polarity isn't standard. Reversed is common, and fatal.
- **Fuse or PTC** at the cell, a thermistor if it charges in a warm box, and never a cell between hard surfaces or above heat (LAY-9).
- **Measure the cell** with a divider the firmware can switch off, or one of at least 200 kΩ in total.

## 7. How long will it run?

> hours = usable capacity ÷ average current. Usable is 80% of the label (*Blueprint default*: cold, age, cut-off).

*Example.* 2000 mAh. Awake for 10 s every 10 minutes at 120 mA. Asleep: ESP32 module 20 µA + regulator 55 µA.

- Average: (120 × 10 + 0.075 × 590) ÷ 600 = 2.07 mA.
- 1600 ÷ 2.07 = 772 h = **32 days**.
- Awake all the time at 90 mA: **18 hours**.

What to change follows from the numbers: 96% of the energy goes into the 10 s awake. Halve that, and the life nearly doubles (62 days). A better regulator would gain under 3%.

Run it: `python3 -m calc battery --capacity 2000 --awake-mA 120 --awake-s 10 --asleep-mA 0.075 --period-s 600 --need-h 720`.

**Dev boards don't sleep well:** their USB chip, power LED and regulator often draw 5–20 mA. Look for a board known for low sleep current, or measure.

## 8. Entry, bulk and distribution

Order at the entry: connector → fuse or PTC → surge protection → reverse protection → bulk → converters. Reasons in [protection](../protection/SKILL.md).

- **Voltage dip** when a load of ΔI jumps in for Δt: ΔV = ΔI × Δt ÷ C. A 0.4 A Wi-Fi burst for 100 µs on 100 µF: 0.4 V. That's too much for 3.3 V, so the regulator, not the capacitor, must respond.
- **Inrush** into C volts-per-second: I = C × dV/dt. 1000 µF charged to 12 V in 10 ms draws 1.2 A. Without a limit, it's whatever the wires allow, and connectors weld.
- **A long lead plus only ceramic capacitors rings,** up to twice the supply at plug-in. Add an electrolytic of a few times the ceramic value: its resistance damps it.

## Common mistakes

| Mistake | Fix |
|---|---|
| AMS1117 on a lithium cell | It drops over 1 V. Use a low-dropout part |
| TP4056 board on a 500 mAh pouch cell | It's set to 1 A, four times too much. 5 kΩ gives 250 mA |
| "600 mA regulator, so 500 mA is fine" | Do the heat sum |
| One 5.1 kΩ joining both CC pins | One each |
| Boost converter's output still live when "off" | Load switch, or a chip with true shutdown |
| Servo and MCU share the dev board's 5 V pin | Feed the servo from the entry point |
| 10 µF 6.3 V 0402 on a 5 V rail | It's about 2 µF there. Bigger package, higher voltage |

## Record it

Every regulator **the design adds** is one entry in `electronics.regulators` (ELEC-8). The `electronics_values` gate does its heat, dropout and rating sums again. A regulator that's already on a module doesn't go here: the power budget covers it. If the design adds none, write `"regulators": []`.

```json
{"id": "u2", "part": "AP2112K-3.3", "kind": "ldo", "rail": "3V3",
 "vin_min_V": 3.6, "vin_max_V": 4.2, "vin_abs_max_V": 6.5, "vout_V": 3.3,
 "dropout_V": 0.25, "i_avg_mA": 120, "i_max_mA": 600,
 "theta_ja_C_W": 184, "ambient_C": 40, "tj_max_C": 150}
```

- `kind` is `ldo`, `buck`, `boost` or `buck_boost`. A switching one also gives its `efficiency` at that load, from the datasheet's curve.
- Each one has a proof of its heat in `proofs.4a`, kind `junction_temp`: from `calc ldo`, or from `calc junction` for a switching one. The `proofs` gate looks for it.
- `rail` is a rail in `architecture.power_budget`. `i_avg_mA` is at least what that rail's loads average, and at most 70% of `i_max_mA`.
- `rail_min_V` is the lowest voltage the loads accept, when that's below `vout_V`.
- The numbers come from the datasheet's **limits** column, not the first page.

**A battery charger goes in the same list,** as kind `charger`. So does a ready-made one, or the one on your dev board: its current has to suit the cell you fit.

```json
{"id": "charger", "part": "MCP73831T-2ACI/OT", "kind": "charger", "rail": "VBAT",
 "vin_min_V": 4.4, "vin_max_V": 5.5, "vin_abs_max_V": 7.0, "vout_V": 4.2, "dropout_V": 0.2,
 "cell_mAh": 2000, "cell_min_V": 2.7, "i_avg_mA": 150, "i_max_mA": 500,
 "theta_ja_C_W": 130, "ambient_C": 40, "tj_max_C": 125}
```

- `rail` is the cell's rail, `vout_V` the full cell's voltage, and `i_avg_mA` the current it's set to.
- `cell_min_V` is where it starts giving full current. `dropout_V` is what it needs over the full cell to go on charging.
- `cell_charge_max_mA` is the cell's own limit, when its datasheet gives one.
- A ready-made board leaves out `theta_ja_C_W` and `tj_max_C`, and needs no proof of its heat. Its `id` is the module's. A switching charger gives its `efficiency`.
- A board that charges and also boosts has an entry for each job, with the same `id`. Its boost converter is a load on the cell's rail, named after the rail it feeds: `"5V": {"peak": 1300, "avg": 200}`.
- On your own board, the proof of its heat comes from `calc charger`.

## Prove it

Per PROOF-1: each rail (`power_rail`, from `calc rail`), each regulator (`current`, `junction_temp`), each converter's inductor and ripple, battery run time (`requirement`). Write the worst corner you used.

## Sources

Read directly: TI SLVA477 (buck design), Diodes Inc. AP2112 (limits, dropout, θJA, quiescent current), Microchip DS20001984H for the MCP73831 (charge current, worst-case dissipation, θJA, where it slows down, charge curve), Top Power's TP4056X datasheet (its resistor table, limits and charge curve), Espressif's hardware guidelines (500 mA supply, 10 µF at the entry), TI SLVA670 (inrush), TI SLYY109 (USB-C currents and how Rp and Rd work). The 5.1, 10, 22 and 56 kΩ values are from TI, Microchip and Infineon pages found by search. Battery voltages and USB's limit of about 10 µF are textbook values to confirm: the cell's datasheet and the USB specification win. The rest are *Blueprint defaults*.

## Your rules

<!-- Add your own power rules here, e.g.
- **PSU-U1.** Always USB-C, never barrel jacks.
-->
