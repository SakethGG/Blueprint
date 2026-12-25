"""Electrical tables and formulas: wire, tracks, regulators, buses, switches.

Each table is the one its design skill prints (tests/test_skills.py compares
them), and each formula is the one the skill teaches. The gates
`electronics_values` and `wiring_complete` import this file.
"""
from __future__ import annotations

import math
from dataclasses import dataclass

E12 = (10, 12, 15, 18, 22, 27, 33, 39, 47, 56, 68, 82)
E24 = (10, 11, 12, 13, 15, 16, 18, 20, 22, 24, 27, 30, 33, 36, 39, 43, 47, 51, 56, 62, 68, 75, 82, 91)
INDUCTORS = (10, 15, 22, 33, 47, 68)


def round_up(value: float, series: tuple[int, ...] = E12) -> float:
    """The next standard value at or above `value`."""
    decade = 10 ** math.floor(math.log10(value)) / 10
    for step in (*series, 10 * series[0]):
        if step * decade >= value * (1 - 1e-9):
            return float(f"{step * decade:.6g}")
    raise AssertionError("unreachable: the next decade starts above any value in this one")


# --------------------------------------------------------------------------
# Wire and connectors (skills/wiring)
# --------------------------------------------------------------------------
COPPER = 1.72e-8                       # ohm metres at 20 °C
GAUGE_LIMIT_MA = {28: 250, 26: 500, 24: 1000, 22: 2000, 20: 3000, 18: 5000, 16: 8000, 14: 12_000, 12: 20_000}  # MOD-6
WIRE_DROP_PCT = 2.0                    # WIRE-2: there and back


@dataclass(frozen=True)
class Connector:
    name: str
    words: tuple[str, ...]             # how a harness may spell it
    amps: float                        # the most to put through one contact: 70% of its rating (WIRE-3)
    thickest_awg: int                  # the largest wire its crimp or solder cup takes


CONNECTORS = (
    Connector("Dupont", ("dupont", "pin header"), 0.5, 22), Connector("JST-SH", ("jst-sh", "qwiic", "stemma"), 0.7, 28),
    Connector("JST-PH", ("jst-ph",), 1.4, 24), Connector("JST-XH", ("jst-xh",), 2.1, 22),
    Connector("XT30", ("xt30",), 15.0, 16), Connector("XT60", ("xt60",), 30.0, 12),
)


def wire_area(awg: int) -> float:
    return math.pi / 4 * (0.127 * 92 ** ((36 - awg) / 39)) ** 2


def wire_ohm_per_m(awg: int) -> float:
    return COPPER / (wire_area(awg) * 1e-6)


def connector_of(name: str) -> Connector | None:
    """The family in 'JST XH 2-pin' or 'Dupont (clipped)'; None for one the table doesn't have."""
    text = (name or "").lower().replace("jst ", "jst-")
    return next((c for c in CONNECTORS if any(w in text for w in c.words)), None)


# --------------------------------------------------------------------------
# PCB copper (skills/pcb-routing)
# --------------------------------------------------------------------------
SHEET_OHM = 0.49e-3                    # one square of 1 oz copper
VIA_A = 0.5                            # ROUTE-5: what to count on from one via


# How far a track warms: rise = K I^a W^b t^c, in amps, mils and degrees C. It's Brooks and Adam's fit to IPC-2152's curves
# ("Trace Currents and Temperatures Revisited", 2015, Table 3-1 and Appendix 6), and KiCad's calculator uses it too. The
# curves are for a board with no plane. Where the paper gives K as a range, this is its worst.
OZ_MIL = 1.378                         # thickness of 1 oz copper
TRACK_OUTER = (215.3, 2.0, -1.15, -1.0)
TRACK_INNER = {0.5: (130.0, 2.0, -1.10, -1.52), 1.0: (200.0, 1.9, -1.10, -1.52), 2.0: (300.0, 2.0, -1.15, -1.52),
               3.0: (300.0, 1.9, -1.15, -1.52)}  # by copper weight
TRACK_FIT_MM = 5.08                    # the widest track those curves cover
# The share of that rise that's left with an unbroken plane under the track, from the same paper's simulations of a 1.6 mm
# board (Table 5-1): 94.7 C alone, 47.9 with a plane across the board, 33.7 with one 0.25 mm under the track
PLANE_SHARE = {"none": 1.0, "other_side": 0.506, "next_layer": 0.356}


def _track_fit(oz: float, inner: bool) -> tuple[float, float, float, float]:
    return TRACK_INNER[min(TRACK_INNER, key=lambda w: abs(w - oz))] if inner else TRACK_OUTER


def track_rise_C(amps: float, width_mm: float, oz: float = 1.0, inner: bool = False, plane: str = "none") -> float:
    """IPC-2152: how much a track warms over the board around it."""
    k, a, b, c = _track_fit(oz, inner)
    return PLANE_SHARE[plane] * k * amps ** a * (width_mm / 0.0254) ** b * (OZ_MIL * oz) ** c


def track_width_mm(amps: float, rise_C: float = 10, oz: float = 1.0, inner: bool = False, plane: str = "none") -> float:
    """The least width that warms by no more than rise_C: the same equation, solved for the width."""
    return (rise_C / track_rise_C(amps, 1.0, oz, inner, plane)) ** (1 / _track_fit(oz, inner)[2])


def track_ohm(length_mm: float, width_mm: float, oz: float = 1.0) -> float:
    return SHEET_OHM / oz * length_mm / width_mm


# --------------------------------------------------------------------------
# Regulators (skills/power)
# --------------------------------------------------------------------------
JUNCTION_MARGIN_C = 25                 # PROOF-2: stay this far under Tj,max
RATING_MARGIN = 1.25                   # PROOF-2, PSU-13: absolute maximum over the highest input
CURRENT_SHARE = 0.7                    # PROOF-2: the part of a regulator's rated current to use
CHARGE_SHARE = 0.5                     # PSU-14: of a cell's capacity in an hour, unless its datasheet says otherwise
CHARGE_TAIL_H = 1.0                    # a charge's last stretch, at a falling current: two makers' curves give 0.8 and 1.1


def linear_heat(vin: float, vout: float, amps: float) -> float:
    return max(vin - vout, 0.0) * amps


def switching_heat(vout: float, amps: float, efficiency: float) -> float:
    return vout * amps * (1 / efficiency - 1)


def junction(ambient_C: float, watts: float, theta_ja: float) -> float:
    return ambient_C + watts * theta_ja


# --------------------------------------------------------------------------
# I²C (skills/digital-interfaces)
# --------------------------------------------------------------------------
I2C_SINK_A = 0.003                     # what a chip must be able to pull down
I2C_LOW_V = 0.4
I2C_MAX_PF = 400
I2C_PF_PER_CHIP, I2C_PF_PER_CM = 10, 1  # Blueprint defaults for an estimate


def i2c_rise_ns(speed_kHz: float) -> float | None:
    """The longest rise time the bus allows; None over 400 kHz, which this doesn't judge."""
    return 1000.0 if speed_kHz <= 100 else 300.0 if speed_kHz <= 400 else None


def i2c_min_ohm(vdd: float) -> float:
    return (vdd - I2C_LOW_V) / I2C_SINK_A


def i2c_max_ohm(capacitance_pF: float, speed_kHz: float) -> float:
    rise = i2c_rise_ns(speed_kHz)
    if rise is None:
        raise ValueError("I2C over 400 kHz isn't covered here: use the parts' own datasheets")
    return rise * 1e-9 / (0.8473 * capacitance_pF * 1e-12)


def parallel(ohms: list[float]) -> float:
    return 1 / sum(1 / r for r in ohms)


# --------------------------------------------------------------------------
# Resistors (skills/components)
# --------------------------------------------------------------------------
RESISTOR_W = {"0402": 0.063, "0603": 0.1, "0805": 0.125, "1206": 0.25, "2512": 1.0}  # use half (CMP-2)


def resistor_package(watts: float) -> str | None:
    """The smallest package that carries this at half its rating."""
    return next((p for p, w in RESISTOR_W.items() if watts <= w / 2 + 1e-12), None)


# --------------------------------------------------------------------------
# Steppers on a current-limiting driver (skills/loads-and-drivers)
# --------------------------------------------------------------------------
STEPPER_DRIVER_OHM = 0.86              # two switches in a row, at their worst: an A4988's. A DRV8825's are 0.64
STEPPER_TORQUE_SHARE = 0.75            # turning over holding torque. Three motors' published curves give 0.78 to 0.93
RMS = math.sqrt(0.5)                   # a coil's average current over the driver's limit, in full steps and microsteps
STEPPER_FLOOR = 1.25                   # room over the least current the driver can hold (Blueprint default)


def stepper_volts(amps: float, ohm: float, henry: float, Nm_per_A: float, steps: int, rad_s: float) -> float:
    """What the supply must give to keep `amps` in a coil at a speed: ST AN4144, equation 6."""
    return amps * math.hypot(ohm, steps / 4 * rad_s * henry) + Nm_per_A * rad_s


def stepper_least_A(volts: float, ohm: float, blank_us: float, chop_kHz: float) -> float:
    """The least RMS current a driver can hold: every cycle it's on for its blank time at least (TMC2209 datasheet, 6.3.1)."""
    return blank_us * chop_kHz / 1000 * volts / ohm


def stepper_full_torque_rad_s(volts: float, amps: float, ohm: float, henry: float, Nm_per_A: float, steps: int) -> float:
    """The speed at which `volts` is just enough: the same equation, solved for the speed."""
    a = Nm_per_A ** 2 - (amps * steps / 4 * henry) ** 2
    b, c = volts * Nm_per_A, volts ** 2 - (amps * ohm) ** 2
    return c / (b + math.sqrt(b ** 2 - a * c))
