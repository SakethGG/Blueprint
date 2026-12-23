# Multirotor drone rules

Applies when `meta.domain` is `multirotor`: stages 2 (architect), 4a and 5 (electronics), 4b (frame), 4c (firmware), 6 (fit check), 8 (guide) and 9 (review), together with the workflow's own packs and [`rules/proofs/common.md`](../proofs/common.md).

## Design thinking

A multirotor is a flying machine with exposed blades and a high-current battery. Get it wrong and it can hurt people. Size it from the payload outwards: payload, then all-up weight, then thrust, then motors, props, ESCs and battery, then flight time. Recheck the loop until the masses converge. Every number comes from a maker's test data or a calculation, never a forum rule of thumb. The flight control software is a proven open stack, and Blueprint designs the hardware it runs on.

## Sizing (stage 2)

- **MR-1. Mass budget.** Itemise the all-up weight (AUW) at maximum take-off weight (MTOW: payload and full battery). Take each item from its datasheet, or from the CAD once it exists. Add 10% for wires, screws and growth (*Blueprint default*) until the CAD masses replace the estimates.
- **MR-2. Thrust-to-weight ≥ 2.0 at MTOW.** Total static thrust ÷ MTOW weight ≥ 2.0, so there's control authority in wind and in a climb (*Blueprint default*; 1.6 is the least anyone flies). Take thrust from the motor maker's test table for that motor, prop and voltage, at the pack's voltage under load (3.5 V per cell), not at full charge.
- **MR-3. Hover throttle ≤ 60% at MTOW.** Interpolate the thrust table for MTOW ÷ number of motors, and read the hover current per motor from the same table.
- **MR-4. Flight time from energy.** t_min = 60 × (capacity_Ah × 0.8) ÷ total hover current_A, at MTOW and without payload. 0.8 is the usable depth of discharge (*Blueprint default*, to protect LiPo). It must meet the requirement. Show the trade: more battery adds mass and hover current, so it gives diminishing returns.
- **MR-5. Battery.** Continuous C-rating × capacity ≥ 1.5 × the total current at full throttle, all motors plus avionics. Component voltage ratings use 4.2 V per cell (4.35 V for LiHV). Low-voltage logic uses 3.3 V per cell. A pack over 100 Wh falls under air-transport limits (IATA): say so in the report.
- **MR-6. ESCs.** Continuous rating ≥ 1.3 × the motor's current at 100% throttle from the thrust table, and burst rating ≥ 1.5×. Rated for at least the pack's cell count, with input capacitors rated ≥ 1.25 × the pack's full voltage.
- **MR-7. Motors and props.** Current at full throttle stays within the motor's rated maximum. Prop tip speed π × D × rpm ÷ 60 stays ≤ 200 m/s at full throttle (about Mach 0.6), for efficiency and noise.
- **MR-8. Clearances.** Adjacent prop discs are ≥ 0.1 × D apart (at least 10 mm). Props are ≥ 10 mm from the frame, the payload and any wire. Nothing sits in a prop's plane within 25 mm of its tip.
- **MR-9. One motor out.** A payload carrier flying over people or carrying something valuable uses six or more motors, which can land with one failed. A quad is allowed when the user accepts, at intake, that one failed motor means a crash. Record the choice and the reason as an assumption.

## Frame (stage 4b)

- **MR-10. Load cases.** All at MTOW, with payload. Margins are from PROOF-2:
  1. **Full thrust:** each motor at its full static thrust from the table, with the reaction torque at the mount (τ = P ÷ ω). Margin ≥ 2.0 on yield.
  2. **Hard landing:** 4 g vertical through the landing gear (*Blueprint default*, roughly a 0.5 m drop onto hard ground). Margin ≥ 1.5 on yield in the arms and centre plates. The landing gear may be designed to give way first, if the proof says so.
  3. **Arm strike:** the AUW × 4 g at one arm tip, sideways. The arm may fail, but the centre plates and the battery mount must hold at least 1.5 × the arm's failure load, so a crash breaks a cheap arm and not the battery bay.
  4. **Payload mount:** payload × 4 g vertical and × 2 g sideways at the hard points. Margin ≥ 2.0.
- **MR-11. Stiffness and vibration.** The arm tip deflects ≤ 1% of the arm's length at full thrust, which keeps the motor axis within about 1°. The arm's first bending and torsion modes, with the motor as a tip mass, stay outside ±20% of the hover rotor frequency and of twice it. As a hand check: f = (1 ÷ 2π) × √(3EI ÷ (L³ × (M + 0.24 m))), where m is the arm's mass. The flight controller is soft-mounted, with an isolator natural frequency ≤ 0.5 × the hover rotor frequency.
- **MR-12. Fasteners that vibrate.** Every machine screw has threadlocker or a nylon-insert nut. No plastic threads carry motor loads. Motor screws engage ≥ 1.5 × D but stay short of the windings: check the length against the motor's thread depth.
- **MR-13. Machined frame materials.** Use the supplier's numbers:
  - Carbon fibre plate is a laminate, so model it as isotropic with its in-plane modulus and take margin ≥ 3.0 on ultimate (PROOF-2). Its edges are conductive and sharp: insulate wires and boards from them, chamfer and seal the edges, and warn that machining its dust is a lung hazard.
  - 6061-T6: yield 276 MPa, E 68.9 GPa. 7075-T6: yield 503 MPa, E 71.7 GPa.

## Electronics (stages 4a and 5)

- **MR-14. Sensor placement.** The IMU sits near the centre of gravity, soft-mounted, ≥ 30 mm from battery leads, ESC power wiring and switching regulators. The magnetometer sits ≥ 100 mm from battery leads and motors, ideally on the GPS mast. Battery leads are twisted.
- **MR-15. The main power path.** Copper or bus bars are sized for the total full-throttle current at ≤ 20 °C rise (IPC-2152, or the wire maker's rating). The battery connector is rated ≥ 1.3 × that current: XT60 30 A, XT90 45 A, AS150 150 A continuous. Use an anti-spark connector or a pre-charge from 6S up.
- **MR-16. Battery sensing.** The flight controller measures pack voltage and current, for low-battery failsafes and logs, and the report gives the calibration steps.
- **MR-17. The flight controller never browns out.** Two independent 5 V supplies feed it through ideal diodes or a power-path IC. Low-ESR bulk capacitance at the ESC inputs, rated ≥ 1.25 × the pack's full voltage, absorbs voltage spikes from the motors.

## Firmware and operation (stage 4c)

- **MR-18. A proven flight stack.** Use ArduPilot or PX4, never a custom flight control loop. The board definition (ArduPilot `hwdef`) matches `interfaces.pin_map`.
- **MR-19. Failsafes, set and listed.** Radio or telemetry loss: return to launch or land. Low battery: return, then land at critical. A geofence with an altitude ceiling and radius. Loss of GPS or the attitude estimate: land. Arming needs a switch and passing pre-arm checks.
- **MR-20. Props off at the bench.** Configuration, motor tests and ESC setup happen with the props removed, and the guide says so on each step.

## Guide, test and review (stages 8 and 9)

- **MR-21. Hazards on the step.** Props stay off until the final flight checks. Charge LiPo with a balance charger, in a fire-safe container, never unattended. Store at 3.8 V per cell, and dispose of swollen or damaged packs. Stay at least 10 m from spinning props on the first hovers.
- **MR-22. Rules for flying.** The report gives the AUW and says that drones over 250 g need registration in most countries, and often a pilot licence and remote ID. Check the local rules (FAA, EASA, DGCA or your country's authority) before flying, and don't fly over people.
- **MR-23. Test flight plan.** In order: motor direction with props off, a thrust stand per motor (within 10% of MR-2's table), a tethered hover, a hover without payload, a hover with payload, and an endurance flight against MR-4. Each has a pass criterion (PROOF-8).
- **MR-24. The payload stays on.** Retain the payload by two independent means (bolts and a strap, for example). Blueprint doesn't design anything to drop or release a payload in flight (R9).

## Gates

| Check | Tool | Pass when |
|---|---|---|
| Flight performance | `gates/multirotor_performance.py`, stage 2 | MR-1 to MR-7 hold, from `architecture.flight` and the maker's thrust table, rescaled to the pack's loaded voltage (thrust) and full charge (current, tip speed) |
| Frame strength | `gates/fea_strength.py` (planned) | MR-10's load cases meet their margins |

## Your rules

<!-- Add your own multirotor rules here, e.g.
- **MR-U1.** Replaces MR-2: thrust-to-weight ≥ 2.5 for filming in wind.
-->
