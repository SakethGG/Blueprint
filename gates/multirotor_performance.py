"""Stage 2 gate, multirotor domain: the drone can lift, hover and fly for long enough (MR-1 to MR-7).

Reads architecture.flight: the mass budget, the motor maker's thrust table for
the chosen motor and prop, the battery, ESCs and props. The table was measured
at one voltage; the gate rescales it with the first-order propeller laws
(rpm in proportion to voltage, so thrust and current go as its square):

  thrust, hover throttle and hover current at the pack's voltage under load,
  3.5 V per cell, the case where thrust is lowest (MR-2)
  current ratings and tip speed at full charge, 4.2 V per cell, the case
  where current and speed are highest (PROOF-5)

Hover current comes from the power at the hover thrust, which doesn't depend
on voltage: I = I_table(thrust) x V_table / V_load. Pass when

  MR-1  mtow_g matches the mass budget plus its contingency (within 2%)
  MR-2  thrust-to-weight >= 2.0 at MTOW
  MR-3  hover throttle <= 60% at MTOW
  MR-4  flight time >= the requirement, at MTOW, using the usable fraction
  MR-5  battery C x capacity >= 1.5 x full-throttle current (motors + avionics)
  MR-6  ESC continuous >= 1.3 x, burst >= 1.5 x the motor's full-throttle current; rated for the cells
  MR-7  the motor's rated current covers full throttle; prop tip speed <= 200 m/s

and each flight proof in proofs.2 matches these numbers (within 5%, PROOF-9).
"""
from __future__ import annotations

import argparse
import math
import sys
from pathlib import Path

from gates.common import GateResult, main

NAME = "multirotor_performance"
V_LOAD_CELL, V_FULL_CELL = 3.5, 4.2
MIN_TW, MAX_HOVER_PCT, BATTERY_X, ESC_CONT_X, ESC_BURST_X, MAX_TIP_MPS = 2.0, 60.0, 1.5, 1.3, 1.5, 200.0


class FlightDataError(ValueError):
    """architecture.flight lacks something the gate needs."""


def _interp(x: float, xs: list[float], ys: list[float]) -> float:
    """Linear interpolation, extended past the ends with the end segments."""
    if x <= xs[0]:
        i = 0
    elif x >= xs[-1]:
        i = len(xs) - 2
    else:
        i = next(k for k in range(len(xs) - 1) if xs[k] <= x <= xs[k + 1])
    x0, x1, y0, y1 = xs[i], xs[i + 1], ys[i], ys[i + 1]
    return y0 if x1 == x0 else y0 + (y1 - y0) * (x - x0) / (x1 - x0)


def need(d: dict, key: str, where: str):
    v = d.get(key)
    if not isinstance(v, (int, float)) or isinstance(v, bool) or v <= 0:
        raise FlightDataError(f"{where}.{key} is missing or not a positive number")
    return float(v)


def numbers(f: dict) -> dict:
    motors, cells = need(f, "motors", "flight"), need(f, "cells", "flight")
    table = f.get("thrust_table") or {}
    v_table = need(table, "voltage_V", "flight.thrust_table")
    pts = sorted((p for p in table.get("points") or [] if isinstance(p, dict)), key=lambda p: p.get("throttle_pct", 0))
    if len(pts) < 3:
        raise FlightDataError("flight.thrust_table.points needs at least 3 points from the maker's test table")
    for i, p in enumerate(pts):
        for k in ("throttle_pct", "thrust_g", "current_A"):
            need(p, k, f"flight.thrust_table.points[{i}]")
    if pts[-1]["throttle_pct"] < 100:
        raise FlightDataError("flight.thrust_table must reach 100% throttle (full thrust and current)")

    v_load, v_full = cells * V_LOAD_CELL, cells * V_FULL_CELL
    k_load, k_full = (v_load / v_table) ** 2, (v_full / v_table) ** 2
    thr = [float(p["throttle_pct"]) for p in pts]
    thrust = [float(p["thrust_g"]) for p in pts]
    amps = [float(p["current_A"]) for p in pts]

    budget = f.get("mass_budget_g") or {}
    if not budget or not all(isinstance(v, (int, float)) for v in budget.values()):
        raise FlightDataError("flight.mass_budget_g needs every item's mass in grams (MR-1)")
    budget_total = sum(budget.values()) * (1 + float(f.get("contingency_pct") or 0) / 100)
    mtow = need(f, "mtow_g", "flight")

    hover_g = mtow / motors
    hover_pct = _interp(hover_g, [t * k_load for t in thrust], thr)
    hover_A = _interp(hover_g, thrust, amps) * v_table / v_load
    avionics = float(f.get("avionics_current_A") or 0)
    bat = f.get("battery") or {}
    cap_Ah = need(bat, "capacity_mAh", "flight.battery") / 1000
    usable = float(f.get("usable_fraction") or 0.8)
    flight_min = 60 * cap_Ah * usable / (motors * hover_A + avionics)

    max_A = amps[-1] * k_full
    total_A = motors * max_A + avionics
    out = {
        "budget_g": budget_total, "mtow_g": mtow,
        "thrust_to_weight": motors * thrust[-1] * k_load / mtow,
        "hover_throttle_pct": hover_pct, "hover_current_A": hover_A, "flight_time_min": flight_min,
        "max_current_A": max_A, "total_current_A": total_A,
        "battery_A": need(bat, "c_rating", "flight.battery") * cap_Ah,
    }
    payload = f.get("payload_g")
    if isinstance(payload, (int, float)) and 0 < payload < mtow:
        empty_A = _interp((mtow - payload) / motors, thrust, amps) * v_table / v_load
        out["flight_time_empty_min"] = 60 * cap_Ah * usable / (motors * empty_A + avionics)
    rpm = pts[-1].get("rpm")
    dia = (f.get("prop") or {}).get("diameter_in")
    if isinstance(rpm, (int, float)) and isinstance(dia, (int, float)):
        out["tip_speed_mps"] = math.pi * dia * 0.0254 * rpm * (v_full / v_table) / 60
    return out


def run(spec: dict, project: Path, args: argparse.Namespace | None = None) -> GateResult:
    r = GateResult(NAME)
    f = (spec.get("architecture") or {}).get("flight")
    if not f:
        r.unverified("MR-1", "architecture.flight is empty: no mass budget or thrust data to judge")
        return r
    try:
        n = numbers(f)
    except FlightDataError as e:
        r.unverified("MR-1", str(e), "architecture.flight")
        return r
    w = "architecture.flight"
    r.checked += 7
    if abs(n["budget_g"] - n["mtow_g"]) / n["mtow_g"] > 0.02:
        r.error("MR-1", f"mtow_g {n['mtow_g']:.0f} g doesn't match the mass budget plus contingency, "
                        f"{n['budget_g']:.0f} g", w)
    tw = n["thrust_to_weight"]
    if tw < MIN_TW:
        r.error("MR-2", f"thrust-to-weight {tw:.2f} at the pack's loaded voltage is under {MIN_TW:g}: "
                        f"bigger motors or props, or less mass", w)
    if n["hover_throttle_pct"] > MAX_HOVER_PCT:
        r.error("MR-3", f"hover at {n['hover_throttle_pct']:.0f}% throttle is over {MAX_HOVER_PCT:g}%", w)
    req = f.get("required_flight_time_min")
    if isinstance(req, (int, float)) and n["flight_time_min"] < req:
        r.error("MR-4", f"flight time {n['flight_time_min']:.1f} min at MTOW (hover {n['hover_current_A']:.1f} A per "
                        f"motor) is under the {req:g} min required", w)
    if n["battery_A"] < BATTERY_X * n["total_current_A"]:
        r.error("MR-5", f"battery gives {n['battery_A']:.0f} A continuous, under {BATTERY_X:g} x the "
                        f"{n['total_current_A']:.0f} A at full throttle ({BATTERY_X * n['total_current_A']:.0f} A)", w)
    esc = f.get("esc") or {}
    max_A = n["max_current_A"]
    if (esc.get("continuous_A") or 0) < ESC_CONT_X * max_A:
        r.error("MR-6", f"ESC continuous {esc.get('continuous_A')} A is under {ESC_CONT_X:g} x the motor's "
                        f"{max_A:.1f} A at full throttle and full charge ({ESC_CONT_X * max_A:.1f} A)", w)
    if (esc.get("burst_A") or 0) < ESC_BURST_X * max_A:
        r.error("MR-6", f"ESC burst {esc.get('burst_A')} A is under {ESC_BURST_X:g} x {max_A:.1f} A", w)
    if (esc.get("cells_max") or 0) < f.get("cells", 0):
        r.error("MR-6", f"ESC is rated for {esc.get('cells_max')}S, the pack is {f.get('cells')}S", w)
    motor_max = (f.get("motor") or {}).get("max_current_A")
    if not isinstance(motor_max, (int, float)):
        r.unverified("MR-7", "flight.motor.max_current_A is missing: the motor's rated current from its datasheet", w)
    elif motor_max < max_A:
        r.error("MR-7", f"motor rated {motor_max:g} A, under {max_A:.1f} A at full throttle and full charge", w)
    tip = n.get("tip_speed_mps")
    if tip is None:
        r.unverified("MR-7", "no rpm at 100% throttle or prop diameter: tip speed not judged", w)
    elif tip > MAX_TIP_MPS:
        r.error("MR-7", f"prop tip speed {tip:.0f} m/s at full charge is over {MAX_TIP_MPS:g} m/s", w)
    if "flight_time_empty_min" in n:
        r.info("MR-4", f"flight time without payload: {n['flight_time_empty_min']:.1f} min")

    margins = {"thrust_to_weight": tw, "hover_throttle": MAX_HOVER_PCT / n["hover_throttle_pct"],
               "battery_current": n["battery_A"] / n["total_current_A"],
               "esc_current": (esc.get("continuous_A") or 0) / max_A}
    if isinstance(req, (int, float)) and req:
        margins["flight_time"] = n["flight_time_min"] / req
    if isinstance(motor_max, (int, float)):
        margins["motor_current"] = motor_max / max_A
    if tip:
        margins["tip_speed"] = MAX_TIP_MPS / tip
    for p in (spec.get("proofs") or {}).get("2") or []:
        k, m = p.get("kind"), p.get("margin")
        if k in margins and isinstance(m, (int, float)) and abs(m - margins[k]) / margins[k] > 0.05:
            r.error("PROOF-9", f"{p.get('id')}: margin {m:.2f} doesn't match the flight data's {margins[k]:.2f} for {k}: "
                               f"redo the proof from architecture.flight", f"proofs.2 {p.get('id')}")
    return r


if __name__ == "__main__":
    sys.exit(main(run, NAME, __doc__))
