---
name: loads-and-drivers
description: How to switch and drive things that take power. Read at stage 4a for any motor, pump, fan, servo, stepper, relay, solenoid, heater, LED strip, speaker or buzzer, at stage 2 for the current it really draws, and at stage 4c for PWM and safe states. Covers low-side and high-side switches, gate resistors, flyback diodes, PWM frequency, H-bridges, stall current, driver choice, stepper drivers and their current limit, LED current, and safe states.
---

# Loads and drivers: switch motors, lights and heaters

## Design thinking

A pin gives 10 mA. A small motor takes 300 mA, and 2 A when it jams. A driver bridges that gap. The load hits back in three ways: it takes a large current at the start, it kicks a high voltage when switched off, and it makes noise all the time in between. A good driver answers all three.

Always design for the load's worst state: **stall for motors, cold for heaters and lamps, short for cables.**

## Rules

- **LOAD-1. Worst-case current first.** Motor stall, solenoid pull-in, heater cold, lamp cold, LEDs all white. If the datasheet doesn't give stall: supply voltage ÷ winding resistance.
- **LOAD-2. Every coil has a path for its current when it's switched off:** a flyback diode, a TVS or a bridge.
- **LOAD-3. Off by default.** A pull-down on every gate and enable (MCU-7).
- **LOAD-4. The switch is chosen at its real gate voltage** (CMP-3), with its heat worked out.
- **LOAD-5. Load current stays out of the logic's ground.** Its return goes straight back to the entry's capacitor on its own wide copper or wire.
- **LOAD-6. Bulk capacitor at the driver:** 100 µF per amp for motors (*Blueprint default*), rated 1.25 × the supply or more, plus 100 nF.
- **LOAD-7. Something limits the current.** A driver with a limit, a fuse, or a supply that folds back. Stall lasting for minutes must not burn anything.
- **LOAD-8. PWM at a sensible frequency:** 20–25 kHz for DC motors and fans (silent), 200 Hz–2 kHz for LEDs, 0.1–1 Hz for heaters.
- **LOAD-9. Braking sends energy back.** A fast motor stopped by its bridge lifts the supply. Bulk capacitance or a clamp absorbs it.
- **LOAD-10. Dangerous loads have a second way to stop:** a thermal cut-out on a heater, an end switch that cuts the motor's power, a normally closed valve.
- **LOAD-11. No mains** (R9). Something that must switch mains uses a bought, certified smart plug or relay box with its own case.
- **LOAD-12. An LED's resistor keeps at least 0.5 V across it,** at the lowest supply (*Blueprint default*). With less, a small change in the supply or the LED swings its brightness and its current.
- **LOAD-13. A stepper's current limit is a number in the design,** not whatever the trimmer was left at. It's at most the motor's rated current and 70% of what the driver carries (PROOF-2). The guide has a step that sets it before the motor first turns.
- **LOAD-14. A stepper's current isn't too low for its driver either.** The driver measures a coil only while it's switched on, and it stays on for its blank time at least. So there's a least current it can hold: blank time × switching frequency × supply ÷ coil resistance. Stay 1.25 times over it (*Blueprint default*), in RMS. Under it, the coils get more current than you set.

## Which switch?

| Load | Driver |
|---|---|
| Under 10 mA | The pin |
| DC, one direction, up to a few amps | N-channel MOSFET, low side |
| Load whose ground must stay connected | P-channel, high side, or a load-switch chip |
| DC motor, both directions | H-bridge chip |
| Stepper | Stepper driver with a current limit: [steppers](#steppers) |
| Brushless motor | An ESC, or a three-phase driver with firmware (SimpleFOC) |
| Servo | A PWM signal, plus its own 5–6 V supply |
| Relay or solenoid coil | MOSFET and diode |
| Many small loads | ULN2803, or a shift register with FET outputs |
| LEDs | Resistor under 20 mA, constant-current driver above |

## The low-side switch

```
 +V ──┬────── load ──────┬── drain
      │                  │
      └──◄|── flyback ───┘     (cathode to +V)
                               gate ── 100 Ω ── pin
 GND ─── source                gate ── 100 kΩ ── GND
```

- **100 Ω** at the gate limits the pin's current and stops ringing. **100 kΩ** holds it off at boot.
- **Flyback diode:** Schottky, rated for the load's full current, right at the load's connector. With PWM, a slow 1N4007 won't do.

*Example.* AO3400A, 12 V, 2 A fan, PWM at 20 kHz from 3.3 V:

- Conduction: 0.27 W (worked out in [components](../components/SKILL.md#mosfets)).
- Switching: with 100 Ω the gate gets about 13 mA, and its 1.8 nC of gate-drain charge moves in 0.14 µs. Loss ≈ ½ × 12 × 2 × 0.28 µs × 20 kHz = 0.07 W.
- Total 0.34 W × 125 °C/W = 42 °C of rise: 82 °C on a 40 °C day. ✓

Run it: `python3 -m calc mosfet --rds-on 48 --hot-factor 1.43 --load 2 --theta-ja 125 --supply 12 --vds-max 30 --freq 20 --qgd 1.8 --gate-ohm 100`.

With a **10 kΩ** gate resistor, "to protect the pin", the same edge takes 14 µs. On and off together take 28 µs out of a 50 µs period. The MOSFET spends most of its life half open, and burns. The gate resistor isn't a detail.

For over about 5 A, or 24 V and above, use a gate-driver chip.

## Motors

- **Stall current sizes everything:** driver, wires, connector, fuse. A 12 V motor with a 3 Ω winding stalls at 4 A, whatever its label says about running.
- **Driver rating:** continuous ≥ running current ÷ 0.7, peak ≥ stall, or an adjustable limit set under both the motor's and driver's.
- Old bridges (L298, L293) lose 2–3 V. Use a MOSFET bridge.

| Size | Look at first |
|---|---|
| Up to 1 A, 3–10 V | DRV8833, TB6612 |
| Up to 3.5 A, 8–40 V | DRV8871 and family |
| 5–30 A | BTS7960-type half bridges, or a bought controller |

- **Noise:** 100 nF across the brushes, twisted wires, bulk at the driver, and distance from sensors.
- **Servos:** a small one takes 700 mA to 1 A when stuck, a large one 2–3 A. Give them their own regulator from the entry, 470–1000 µF beside their connector, and a common ground.
- **Brushless and drones:** the domain pack's rules win (MR-).

Mechanical side: [shafts-and-drives](../shafts-and-drives/SKILL.md).

## Steppers

A stepper driver switches the supply on and off fast enough to hold each coil at the current you set, whatever the supply's voltage. That one number, the **current limit**, decides the torque, the heat and the pull on the shaft (LOAD-13).

| Driver board | Motor supply | Per coil, bare | Per coil, at most | Logic | STEP pulse |
|---|---|---|---|---|---|
| A4988 | 8–35 V | 1 A | 2 A, cooled | 3–5.5 V | 1 µs or longer |
| DRV8825 | 8.2–45 V | 1.5 A | 2.2 A, cooled | 3.3 or 5 V | 1.9 µs or longer |
| TMC2209 | 5.5–29 V | 1.4 A RMS | 2 A RMS, half the time (1 s on, 1 s resting) | 3.3 or 5 V | 0.1 µs or longer |

- **Take 70% of the rating.** A bare A4988 is for a limit of 0.7 A, a bare DRV8825 for 1 A.
- **RMS or peak?** An A4988's or a DRV8825's limit is the current's peak. A TMC2209 is set in RMS: multiply by 1.41 to compare.
- **Count on half the torque on the label.** The label is for a motor standing still with its rated current in both coils at once. A driver set to that number gives them 70% of it, and a turning motor loses some more.
- **The torque holds up to a certain speed, then falls as 1 ÷ speed.** Twice the supply voltage moves that speed about twice as high.
- **The supply gives far less than the coils carry.** Standing still, it only feeds the heat: limit² × the resistance of one coil plus the driver's switches. When the motor turns, the work comes on top. That sum goes in the power budget (ELEC-2), not the coil current.
- **A gentle current has a floor (LOAD-14).** A big motor turned down for silence meets it first, because its coils have little resistance. A TMC2209 is on for 1.33 µs at least (16 clocks) and switches at 35 kHz unless you change it. From 12 V, a 1.5 Ω motor then gets 0.38 A RMS or more, whatever you asked for. At 23 kHz (`PWM_FREQ` 0) it's 0.25 A. The calculator checks it: add `--blank-us 1.33 --chop-kHz 23.4`.
- **StealthChop measures the motor before it first moves.** Switch the driver on, send one step so that the full current flows, and wait 150 ms before you turn it. Without that, the first turns run on a guess.

*Example.* A motor rated 1.5 A, 2.1 Ω, 5 mH and 0.42 N·m, limited to 1 A from 12 V. The supply gives 0.25 A standing still, and 0.30 A turning 0.05 N·m at 120 rpm. The motor has 0.15 N·m there, 3 times what the load needs, and holds it up to 242 rpm. Run it: `python3 -m calc stepper --limit 1.0 --supply 12 --coil-ohm 2.1 --coil-mH 5 --rated 1.5 --holding 0.42 --load 0.05 --rpm 120 --driver-A 1.5`.

So four numbers from the motor's listing are enough, without a torque curve. Compared with the six curves one maker prints (three NEMA 17s, each at 24 V and 48 V), the calculator gives 73–107% of the measured torque, nearly always under it.

Around the driver:

- **Capacitor:** 100 µF or more across the motor supply, right at the board (LOAD-6). Without one, long supply wires can make spikes past an A4988's 35 V, even from 12 V.
- **Set the limit with a meter** in series with one coil, in full steps and with no STEP pulses. It reads 70% of the limit, and the calculator prints that number for the guide. The current at the supply tells you nothing about it.
- **Enable is active low, and a DRV8825 pulls its own low:** the motor is on as soon as it has power. A 10 kΩ from EN to the logic supply keeps it off until the firmware is ready (LOAD-3). RESET and SLEEP must be high, or nothing moves.
- **Never plug in or unplug a motor that's powered.** It can kill the driver.
- **Coil wires carry the limit,** so that's their `current_mA` in the harness. Twist each coil's pair.
- **Standing still makes as much heat as turning.** If nothing pushes back, switch the driver off when it stops, or use one that lowers its holding current by itself.

## Relays and solenoids

- Coil current × coil resistance: a 5 V, 70 Ω relay takes 71 mA. A pin can't.
- Diode across the coil. It slows the release a little. A 24 V zener in series with it releases faster.
- Solenoids need full current only to pull in. Dropping to 30–50% by PWM after 100 ms saves heat.
- For DC under 5 A, a MOSFET is quieter, smaller and lives longer than a relay.

## LEDs

- R = (V − V_LED) ÷ I. 5 V, red at 2.0 V, 10 mA: 300 → 330 Ω. As an indicator, 1–2 mA is plenty. Run it: `python3 -m calc led --supply 5 --led 2.0 --current 10`.
- **Blue and white** drop about 3.0 V. From 3.3 V only 0.3 V is left, so brightness swings wildly (LOAD-12). Feed them from 5 V.
- Never put LEDs in parallel on one resistor.
- **Power LEDs:** a constant-current driver and a heat path. Assume 70% of the power becomes heat.
- **Addressable strips:** 60 mA per LED at full white. 60 LEDs: 3.6 A, 18 W. Limit brightness in firmware **and** size the supply for what a bug could do, or fuse it. Feed power in every 50–100 LEDs. Data level: see [digital-interfaces](../digital-interfaces/SKILL.md#levels).

## Heaters

- R = V² ÷ P. A 12 V, 24 W pad: 6 Ω, 2 A.
- Three layers: a controlling sensor **on** the heater, a firmware limit on temperature and time, and a **thermal fuse or cut-out in series** that needs no firmware (LOAD-10).
- A MOSFET fails shorted. That means full power for ever. The cut-out is for that day.

## Sound

- Buzzer: active (just power) or passive (needs a tone). A magnetic one is a coil: diode.
- Speaker: a class-D I²S amplifier (MAX98357 type) from 5 V. 3 W into 4 Ω peaks at over 1 A. Twist its wires.

## Common mistakes

| Mistake | Fix |
|---|---|
| Motor driver sized for the running current | Stall |
| Diode the wrong way round | Its band points to + |
| Ground wire of the pump through the breadboard to the ESP32 | LOAD-5 |
| Heater with only a firmware limit | LOAD-10 |
| Servo jitters and the MCU resets | Own supply, 1000 µF |
| Twice the coil current in the power budget, for a stepper | The heat and the work: `calc stepper` |
| Stepper driver's trimmer left as it came | LOAD-13 |
| A 1.7 A stepper set to 0.3 A "to run quietly" | It may get more than that: LOAD-14 |

## Prove it

Every switch over 1 A: conduction loss, switching loss if PWM, and junction temperature (PROOF-1, kinds `current` and `junction_temp`). Stall: say what limits it, and for how long everything survives. Every stepper: its limit against the motor and the driver (from above and from below), and its torque at speed (`calc stepper ... --proof P-ELEC-3 --decision ...`).

## Sources

Read directly: AO3400A datasheet, TI SLVA959 (motor driver layout, bulk capacitance placement), TI SLUA618 (gate charge and switching). For steppers: Pololu's A4988 and DRV8825 pages (supply, current, step pulse, capacitor, setting the limit), the Allegro A4988 and TI DRV8825 datasheets (on-resistance, 71% of the limit in full steps, enable), ST AN4144 (the voltage a coil needs at speed) and Schneider Electric Motion's NEMA 17 sheet R060210 (the example motor and the curves). The TMC2209's figures, its least current (6.3.1) and its tuning before the first move (6.1) are from its datasheet, revision 1.03. Motor, relay, LED and servo currents are typical textbook values: use your part's own. Driver suggestions are *Blueprint defaults*, to look up live (R3).

## Your rules

<!-- Add your own driver rules here, e.g.
- **LOAD-U1.** TMC2209 for all steppers.
-->
