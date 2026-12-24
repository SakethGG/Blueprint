"""Stage 4a gate: the MCU's pins, the regulators and the I2C buses work on paper.

Reads spec.electronics (ELEC-8) with the pin map and the power budget, and does
the sums again with the tables in calc/electrical.py and calc/mcu_pins.py. Pass
when:

  - no signal uses a pin the memory or the board already has, drives an
    input-only pin, or sits on a boot pin without its reason in
    interfaces.pin_notes (ELEC-6)
  - each regulator still regulates at its lowest input (PSU-3), survives its
    highest (PSU-13), stays 25 °C under its hottest junction and within 70% of
    its current (PROOF-2), and agrees with the power budget (ELEC-2, PROOF-9);
    the rail it feeds from still has its margin with what it really draws
  - each battery charger charges its cell at a current the cell may take
    (PSU-14), and passes the same checks on its input and its heat
  - each I2C bus has pull-ups its chips can pull down and that are quick enough
    for its speed (BUS-4), and no two devices on one address (BUS-5)

A design with no regulator of its own, or no I2C, says so with an empty list. A
missing list, a charger or an MCU nobody recorded, or a number the datasheet
gives and the spec doesn't, is NOT CHECKED. `python -m calc ldo`, `junction`,
`charger` and `i2c` do the same sums while you design.
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

from calc import electrical as el
from calc import mcu_pins
from gates.common import (LITHIUM, GateResult, absent, main, mcu_module_id, number, peak_mA, pin_map, qualify,
                          total_peak_mA, workflow)
from gates.proofs_complete import MIN_MARGIN

NAME = "electronics_values"
EPS = 1e-9
BUCK_HEADROOM = 0.9     # PSU-3: a buck's output is at most this part of its input
AMBIENT_C = 40.0
SAG = 0.88              # a rail's lowest voltage over its name's: USB after a cable gives 4.4 of its 5 V
ADDRESSES = range(0x08, 0x78)  # the rest are reserved by the I2C bus itself
PULL_UPS = (10_000, 4_700, 2_200, 1_500, 1_000)
_REGULATOR = re.compile(r"\b(buck|boost|regulator|converter|ldo|dc-?dc|step[- ]?(up|down)|u?bec)\b", re.I)
_NOT_A_REGULATOR = re.compile(r"level|logic|ttl|uart|serial|\badc\b|\bdac\b|analog", re.I)
# The words of a rail's source. A part that makes it: a regulator, a part number (TPS63020) or its place on the schematic
# (U3). A cell's name looks like a part number too (CR2032, INR18650)
_PART = re.compile(_REGULATOR.pattern + r"|\b(U|IC)\d+\b|\b(?!(CR|BR|LI?R|U[RS]|[IN][CFMN]R)\d)[A-Z]{2,}\d{3,}", re.I)
# what comes in from outside, or on a bought board; what only passes a rail on; and a bought board that has its own regulator
_FROM_OUTSIDE = re.compile(r"usb|batter|cell|18650|mah\b|li-?ion|li-?po|ni-?mh|alkaline|\bAA+\b|power ?bank|adapt|charger|"
                           r"jack|supply|solar|panel|barrel|host|cable|(?<!power )module", re.I)
_PASSED_ON = re.compile(r"switch(?!ing|ed|[- ]?mode)|fuse|fet\b|diode|ferrite|bead|protect", re.I)
_BOARD = r"dev ?kit|dev(elopment)? board|module['’]s"
_ON_THE = re.compile(r"\b(on|in|of) (the |its |an? )?([\w-]+ ){0,2}$", re.I)
_CHARGED_OUTSIDE = re.compile(r"external|outside|balance|bench|wall charger|on the ground|off[- ](the )?board", re.I)
_RAIL_VOLTS = re.compile(r"(?<![\d.])(\d+(?:\.\d+)?)V(\d*)", re.I)
_SDA = re.compile(r"(?<![A-Z])SDA(?![A-Z])", re.I)
_I2C = re.compile(r"(?<![A-Z])(SDA|SCL)(?![A-Z])", re.I)  # SCLK is an SPI clock
_NO_ADDRESS = re.compile(r"level|shift|translat|\bhub\b|split|connector|cable|pull-?up|isolat|extender", re.I)


def run(spec: dict, project: Path, args: argparse.Namespace | None = None) -> GateResult:
    r = GateResult(NAME)
    electronics = spec.get("electronics") or {}
    judge_pins(r, spec, electronics)
    judge_regulators(r, spec, electronics.get("regulators"))
    judge_buses(r, spec, electronics.get("i2c_buses"))
    return r


def modules_of(spec: dict) -> dict[str, dict]:
    return {m.get("id"): m for m in (spec.get("wiring") or {}).get("modules") or []}


# --------------------------------------------------------------------------
# The MCU's pins
# --------------------------------------------------------------------------
def judge_pins(r: GateResult, spec: dict, electronics: dict) -> None:
    mcu = mcu_module_id(spec)
    pins = {s: e for s, e in pin_map(spec).items() if ":" not in e["pin"] or e["pin"].split(":")[0] == mcu}
    if not pins:
        return
    part, own = electronics.get("mcu_part"), electronics.get("mcu_pins") or {}
    if not part:
        r.unverified("ELEC-8", "electronics.mcu_part is missing: give the MCU's full module or board name, such as "
                               "ESP32-S3-WROOM-1-N16R8. Its last letters say which pins its memory takes")
        return
    chip = mcu_pins.find(part)
    if not chip and not own:
        r.unverified("ELEC-6", f"Blueprint has no pin table for {part}: give its boot, input-only and reserved pins in "
                               f"electronics.mcu_pins, with the datasheet's page (skills/microcontrollers/SKILL.md)")
        return
    notes = (spec.get("interfaces") or {}).get("pin_notes") or {}
    for signal, entry in pins.items():
        r.checked += 1
        where, name = f"pin_map {signal}", mcu_pins.pin_name(entry["pin"])
        remarks = _own_remarks(own, name, entry["dir"])
        if chip and name.startswith("GPIO"):
            remarks += mcu_pins.judge(part, entry["pin"], entry["dir"], signal)
        elif chip:
            r.unverified("ELEC-6", f"{signal} is on {entry['pin']!r}, which isn't a GPIO's name on the {chip.name}: write it "
                                   f"as GPIO<number>, so it can be checked", where)
        boot = False
        for remark in remarks:
            if remark.level == "error":
                r.error("ELEC-6", f"{signal}: {remark.message}", where)
            elif remark.level == "warning":
                r.warn("MCU-2", f"{signal}: {remark.message}", where)
            elif not boot:
                boot = True
                if notes.get(signal):
                    r.info("ELEC-6", f"{signal}: {remark.message}. The reason given: {notes[signal]}", where)
                else:
                    r.error("ELEC-6", f"{signal}: {remark.message}. Move it, or say in interfaces.pin_notes.{signal} what "
                                      f"holds it right at reset", where)


def _own_remarks(own: dict, name: str, direction: str | None) -> list[mcu_pins.Remark]:
    """The same judgement from the pin lists the design gives for its own chip."""
    listed = {k: {mcu_pins.pin_name(p) for p in own.get(k) or []} for k in ("reserved", "input_only", "strapping")}
    out = []
    if name in listed["reserved"]:
        out.append(mcu_pins.Remark("error", f"{name} is reserved for the memory or the board itself (mcu_pins.reserved)"))
    if name in listed["input_only"] and direction in ("out", "io"):
        out.append(mcu_pins.Remark("error", f"{name} is input-only (mcu_pins.input_only): it can't drive an output"))
    if name in listed["strapping"]:
        out.append(mcu_pins.Remark("strapping", f"{name} is read at reset to choose how the chip boots "
                                                f"(mcu_pins.strapping)"))
    return out


# --------------------------------------------------------------------------
# Regulators
# --------------------------------------------------------------------------
def judge_regulators(r: GateResult, spec: dict, regulators: list[dict] | None) -> None:
    if regulators is None:
        r.unverified("ELEC-8", "electronics.regulators is missing: list every regulator the design adds "
                               "(skills/power/SKILL.md says what goes in each), or write [] when it adds none")
        return
    rails = {rail.get("rail"): rail for rail in (spec.get("architecture") or {}).get("power_budget") or []}
    modules = modules_of(spec)
    listed, fed = {x.get("id") for x in regulators}, {x.get("rail") for x in regulators}
    for mid, m in modules.items():
        gives_power = any(p.get("kind") == "power_out" for p in m.get("pins") or [])
        name = m.get("name") or ""
        if gives_power and mid not in listed and m.get("role") != "mcu" and _REGULATOR.search(name) \
                and not _NOT_A_REGULATOR.search(name):
            r.unverified("ELEC-8", f"module {mid} ({name}) looks like a regulator the design adds: list it in "
                                   f"electronics.regulators", f"module {mid}")
    boards = bought_boards(spec)
    chargers = " ".join(f"{x.get('part')} {x.get('id')}" for x in regulators if x.get("kind") == "charger").lower()
    for name, rail in rails.items():
        source = rail.get("source") or ""
        if name not in fed and made_here(source, name, rails, boards, chargers):
            r.unverified("ELEC-8", f"rail {name} comes from {source or 'no source'!r}, and no entry in "
                                   f"electronics.regulators feeds it: add its regulator, a ready-made one too. If no "
                                   f"part of the design makes it, ask the user to confirm that", f"power_budget {name}")
    block = charging_block(spec)
    if block and "charger" not in {x.get("kind") for x in regulators}:
        r.unverified("ELEC-8", f"the design charges a lithium cell (block {block}), and electronics.regulators has no charger: "
                               f"add it as kind charger, even a ready-made one, so its current can be checked against the "
                               f"cell (PSU-14)", f"architecture.blocks {block}")
    if not regulators:
        r.checked += 1
        r.info("ELEC-8", "the design adds no regulator of its own")
    for x in regulators:
        r.checked += 1
        judge_regulator(r, x, rails, ready_made=x.get("id") in modules,
                        two_jobs=sum(y.get("id") == x.get("id") for y in regulators) > 1)


def bought_boards(spec: dict) -> str:
    """A pattern for a board with a regulator of its own. In modules mode the MCU's board goes by its name too."""
    words = [_BOARD]
    if workflow(spec)["electronics_mode"] == "modules":
        mcu = modules_of(spec).get(mcu_module_id(spec)) or {}
        name = f"{mcu.get('name') or ''} {(spec.get('electronics') or {}).get('mcu_part') or ''}"
        words += ["mcu", "(on-?)?board"] + [w for w in re.findall(r"\w{3,}", name) if not (
            _FROM_OUTSIDE.search(w) or _REGULATOR.search(w) or w.lower() in ("with", "for", "and", "the", "type"))]
    return rf"\b({'|'.join(words)})"


def made_here(source: str, name: str, rails: dict[str, dict], boards: str, chargers: str) -> bool:
    """A part of the design makes this rail, going by the words of its source. When they don't tell, the answer is yes."""
    parts, board = list(_PART.finditer(source)), re.search(boards, source, re.I)
    if board and (not parts or board.start() <= parts[0].start() or _ON_THE.search(source[:board.start()])):
        return False  # "DevKitC regulator", "LDO on the dev kit", but not "LDO for the dev kit"
    if _REGULATOR.search(source):
        return True
    if _PASSED_ON.search(source):
        return False
    if parts:
        return any(p.group().lower() not in chargers for p in parts)
    return not (_FROM_OUTSIDE.search(source)
                or any(o and o != name and o in source and rail_volts(o) == rail_volts(name) for o in rails))


def charging_block(spec: dict) -> str | None:
    """The architecture's block that charges a lithium cell inside the device. None when there's no such cell or block."""
    says = {b.get("id"): f"{b.get('function', '')} {b.get('choice', '')}"
            for b in (spec.get("architecture") or {}).get("blocks") or []}
    if not re.search(LITHIUM, " ".join(says.values()), re.I):
        return None
    return next((bid for bid, text in says.items()
                 if re.search("charg", text, re.I) and not _CHARGED_OUTSIDE.search(text)), None)


def judge_regulator(r: GateResult, x: dict, rails: dict[str, dict], ready_made: bool, two_jobs: bool) -> None:
    rid = x.get("id") or "?"
    where = f"electronics.regulators#{rid}"
    if absent(x, "vin_min_V", "vin_max_V", "vout_V"):
        r.unverified("ELEC-8", f"{rid}: {', '.join(absent(x, 'vin_min_V', 'vin_max_V', 'vout_V'))} missing", where)
        return
    low, high, out = (number(x, k) for k in ("vin_min_V", "vin_max_V", "vout_V"))
    if low > high:
        r.error("ELEC-8", f"{rid}: its lowest input, {low:g} V, is over its highest, {high:g} V", where)
    judge_input(r, x, rid, where, low, high, out)
    if x.get("kind") == "charger":
        judge_charge(r, x, rid, where)
        judge_charger_heat(r, x, rid, where, high, out, ready_made)
    else:
        judge_heat(r, x, rid, where, high, out, ready_made)
    if rail := rail_of(r, x, rid, where, rails):
        if x.get("kind") != "charger":  # the cell is what feeds that rail, and the charger only fills the cell
            judge_rail(r, x, rid, where, out, rail)
        judge_draw(r, x, rid, where, low, out, rails, two_jobs)


def judge_input(r: GateResult, x: dict, rid: str, where: str, low: float, high: float, out: float) -> None:
    kind, floor, dropout = x.get("kind"), number(x, "rail_min_V") or out, number(x, "dropout_V")
    if kind == "ldo" and dropout is None:
        r.unverified("PSU-3", f"{rid}: dropout_V is missing: the datasheet's largest, at this current", where)
    elif kind == "ldo" and low - dropout < floor - EPS:
        r.error("PSU-3", f"{rid}: at {low:g} V in it gives {low - dropout:.3g} V, under the {floor:g} V its loads need: stop "
                         f"at {floor + dropout:.3g} V in, or use a buck-boost", where)
    elif kind == "buck" and low < out / BUCK_HEADROOM - EPS:
        r.error("PSU-3", f"{rid}: a buck needs about {out / BUCK_HEADROOM:.3g} V in to hold {out:g} V, and gets {low:g} V: "
                         f"use a buck-boost, or a higher input", where)
    elif kind == "charger" and number(x, "efficiency") is None and low - (dropout or 0) < out - EPS:
        r.error("PSU-3", f"{rid}: from {low:g} V in it can't fill a cell to {out:g} V: it needs "
                         f"{out + (dropout or 0):.3g} V, so a shorter or thicker cable, or a switching charger", where)
    elif kind == "boost" and high >= out:
        r.error("PSU-3", f"{rid}: its input reaches {high:g} V and its output is {out:g} V: past that the output follows "
                         f"the input up. Use a buck-boost", where)
    most = number(x, "vin_abs_max_V")
    if most is None:
        r.unverified("PSU-13", f"{rid}: vin_abs_max_V is missing: the datasheet's absolute maximum input", where)
    elif most < el.RATING_MARGIN * high - EPS:
        r.error("PSU-13", f"{rid}: {high:g} V in against an absolute maximum of {most:g} V: it needs "
                          f"{el.RATING_MARGIN * high:.3g} V or more", where)


def judge_heat(r: GateResult, x: dict, rid: str, where: str, high: float, out: float, ready_made: bool) -> None:
    linear, average, most = x.get("kind") == "ldo", number(x, "i_avg_mA"), number(x, "i_max_mA")
    missing = absent(x, "i_avg_mA", "i_max_mA")
    # a bought converter board gives a current rating, not a thermal resistance; a linear one still has to shed V x I
    if linear or not ready_made:
        missing += absent(x, *(() if linear else ("efficiency",)), "theta_ja_C_W", "tj_max_C")
    if missing:
        r.unverified("PROOF-2", f"{rid}: {', '.join(missing)} missing: its heat and its load can't be judged without the "
                                f"datasheet's numbers", where)
    if average is None:
        return
    if most is not None and average > el.CURRENT_SHARE * most + EPS:
        r.error("PROOF-2", f"{rid}: {average:g} mA on average is over 70% of its {most:g} mA: use one rated "
                           f"{average / el.CURRENT_SHARE:.0f} mA or more", where)
    if not (linear or number(x, "efficiency")):
        return
    watts = el.linear_heat(high, out, average / 1000) if linear \
        else el.switching_heat(out, average / 1000, number(x, "efficiency"))
    judge_junction(r, x, rid, where, watts, "use a switching regulator, a lower input, or a package that sheds more heat"
                   if linear else "use a package that sheds more heat, or a more efficient part")


def judge_junction(r: GateResult, x: dict, rid: str, where: str, watts: float, fix: str) -> None:
    theta, hottest, ambient = number(x, "theta_ja_C_W"), number(x, "tj_max_C"), number(x, "ambient_C")
    if theta is None or hottest is None:
        return  # said already, or a ready-made board
    ambient = AMBIENT_C if ambient is None else ambient
    junction, limit = el.junction(ambient, watts, theta), hottest - el.JUNCTION_MARGIN_C
    if junction > limit + EPS:
        r.error("PROOF-2", f"{rid}: {watts:.2g} W at {theta:g} °C/W takes its junction to {junction:.0f} °C in "
                           f"{ambient:g} °C air, and {limit:g} °C is the most to allow: {fix}", where)
    else:
        r.info("PROOF-2", f"{rid}: its junction reaches {junction:.0f} °C, {limit:g} °C allowed", where)


def judge_charge(r: GateResult, x: dict, rid: str, where: str) -> None:
    """PSU-14 and the part's rating: the current it's set to suits the cell and the charger."""
    amps, cell, most = number(x, "i_avg_mA"), number(x, "cell_mAh"), number(x, "i_max_mA")
    if missing := absent(x, "i_avg_mA", "cell_mAh"):
        r.unverified("PSU-14", f"{rid}: {' and '.join(missing)} missing: the charge current it's set to and the cell's "
                               f"capacity say whether the cell may take it", where)
    else:
        sheet = number(x, "cell_charge_max_mA")
        allowed = sheet or el.CHARGE_SHARE * cell
        if amps > allowed + EPS:
            why = "the most its datasheet allows" if sheet else \
                "half its capacity in an hour. If its datasheet allows more, write that in cell_charge_max_mA"
            r.error("PSU-14", f"{rid}: it charges a {cell:g} mAh cell at {amps:g} mA. Set it to {allowed:g} mA or less: {why}",
                    where)
    if most is None:
        r.unverified("PROOF-2", f"{rid}: i_max_mA is missing: the most its datasheet lets it charge at", where)
    elif amps and amps > most + EPS:
        r.error("PROOF-2", f"{rid}: it's set to {amps:g} mA, and its datasheet allows {most:g}", where)


def judge_charger_heat(r: GateResult, x: dict, rid: str, where: str, high: float, out: float, ready_made: bool) -> None:
    """A linear charger is hottest on an empty cell: it burns the whole difference."""
    amps, empty, efficiency = number(x, "i_avg_mA"), number(x, "cell_min_V"), number(x, "efficiency")
    missing = absent(x, *(() if efficiency else ("cell_min_V",)), *(() if ready_made else ("theta_ja_C_W", "tj_max_C")))
    if missing:
        r.unverified("PROOF-2", f"{rid}: {', '.join(missing)} missing: its heat can't be judged without the datasheet's "
                                f"numbers. cell_min_V is the emptiest cell it charges at full current", where)
    if amps is None or not (efficiency or empty):
        return
    per_A = el.switching_heat(out, 1.0, efficiency) if efficiency else el.linear_heat(high, empty, 1.0)
    watts, theta, hottest = per_A * amps / 1000, number(x, "theta_ja_C_W"), number(x, "tj_max_C")
    if theta is None:
        r.info("PROOF-2", f"{rid}: it makes up to {watts:.2g} W on an empty cell, and slows itself down when it's hot: "
                          f"keep it clear of the cell and of printed walls (LAY-9)", where)
    elif hottest is not None:
        ambient = number(x, "ambient_C")
        cool = hottest - el.JUNCTION_MARGIN_C - (AMBIENT_C if ambient is None else ambient)
        most = int(max(0.0, 1000 * cool / theta / per_A))
        judge_junction(r, x, rid, where, watts, f"charge at {most} mA or less, use a bigger package, or a switching charger")


def rail_volts(name: str) -> float | None:
    """'3V3' -> 3.3, '5V_USB' -> 5, '12V' -> 12; None for a name like VBAT."""
    m = _RAIL_VOLTS.search(name or "")
    if not m:
        return None
    return float(f"{m.group(1)}.{m.group(2)}") if m.group(2) and "." not in m.group(1) else float(m.group(1))


def rail_of(r: GateResult, x: dict, rid: str, where: str, rails: dict[str, dict]) -> dict | None:
    """The rail in the power budget that this regulator feeds, or the finding that there's none."""
    name = x.get("rail")
    if not name:
        r.unverified("ELEC-8", f"{rid}: say which rail in architecture.power_budget it feeds (rail)", where)
    elif name not in rails:
        r.error("ELEC-2", f"{rid}: it feeds {name!r}, and the power budget has no such rail", where)
    return rails.get(name)


def judge_rail(r: GateResult, x: dict, rid: str, where: str, out: float, rail: dict) -> None:
    name = rail["rail"]
    says = rail_volts(name)
    if says and abs(out - says) > 0.05 * says:
        r.error("ELEC-2", f"{rid}: it makes {out:g} V for a rail called {name}", where)
    capacity, most, average = number(rail, "capacity_mA"), number(x, "i_max_mA"), number(x, "i_avg_mA")
    if capacity and most and capacity > most + EPS:
        r.error("ELEC-2", f"{rid}: the power budget counts on {capacity:g} mA from it, and its datasheet gives {most:g}",
                where)
    loads = (rail.get("loads_mA") or {}).values()
    averages = [number(v, "avg") if isinstance(v, dict) else None for v in loads]
    if None in averages:
        r.warn("ELEC-2", f"rail {name}: not every load gives its average current, so {rid}'s i_avg_mA can't be compared "
                         f"with them", f"power_budget {name}")
    elif average is not None and average < sum(averages) * 0.98:
        r.error("PROOF-9", f"{rid}: i_avg_mA is {average:g} and the loads on {name} average {sum(averages):g} mA: use the "
                           f"power budget's number", where)


def judge_draw(r: GateResult, x: dict, rid: str, where: str, low: float, out: float, rails: dict[str, dict],
               two_jobs: bool) -> None:
    """ELEC-2, one rail up: the rail it takes its power from keeps its margin with what it really draws."""
    kind, efficiency = x.get("kind"), number(x, "efficiency")
    gives = number(x, "i_avg_mA") if kind == "charger" else total_peak_mA(rails[x["rail"]])
    linear = kind == "ldo" or kind == "charger" and not efficiency
    if not gives or not (linear or efficiency):
        return  # said already, or nothing on its rail yet
    # on a board that charges and boosts, the load with its id is the charger's
    names = [x["rail"]] if two_jobs and kind != "charger" else [rid, x["rail"]]
    above = [(rail, name) for rail in rails.values() if rail.get("rail") != x["rail"]
             for name in (rail.get("loads_mA") or {}) if name in names]
    if not above:
        r.warn("ELEC-2", f"{rid}: no rail in the power budget has it as a load ({' or '.join(map(repr, names))}), so what it "
                         f"draws from its source isn't counted", where)
    for rail, name in above:
        capacity, counted, total = number(rail, "capacity_mA"), peak_mA(rail["loads_mA"][name]), total_peak_mA(rail)
        if not capacity or total is None:
            continue  # power_budget says so
        volts = max(low, SAG * (rail_volts(rail["rail"]) or 0))
        draws = gives if linear else gives * out / (efficiency * volts)
        total += max(0.0, draws - counted)
        if draws > counted + EPS and capacity < MIN_MARGIN["power_rail"] * total - EPS:
            at = "" if linear else f" at {volts:.3g} V"
            r.error("ELEC-2", f"{rid}: it draws {draws:.0f} mA from {rail['rail']}{at}, and the power budget counts "
                              f"{counted:g}. With that, {rail['rail']} peaks at {total:.0f} mA against {capacity:g} mA, and "
                              f"needs {MIN_MARGIN['power_rail'] * total:.0f}", where)


# --------------------------------------------------------------------------
# I2C
# --------------------------------------------------------------------------
def judge_buses(r: GateResult, spec: dict, buses: list[dict] | None) -> None:
    signals = [s for s in pin_map(spec) if _I2C.search(s)]
    if buses is None:
        r.unverified("ELEC-8", "electronics.i2c_buses is missing: list every I2C bus (skills/digital-interfaces/SKILL.md "
                               "says what goes in each), or write [] when there is none")
    elif not buses and signals:
        r.unverified("ELEC-8", f"electronics.i2c_buses is empty, but the pin map has {', '.join(signals)}: record the bus, "
                               f"or rename the signals if they aren't I2C")
    elif not buses:
        r.checked += 1
        r.info("ELEC-8", "the design has no I2C bus")
    for bus in buses or []:
        r.checked += 1
        where = f"electronics.i2c_buses#{bus.get('id') or '?'}"
        judge_addresses(r, bus, where)
        judge_devices(r, spec, bus, where)
        judge_pull_ups(r, bus, where)


def judge_addresses(r: GateResult, bus: dict, where: str) -> None:
    seen: dict[int, str] = {}
    for d in bus.get("devices") or []:
        ref = d.get("ref")
        try:
            address = int(d.get("address") or "", 16)
        except ValueError:
            r.unverified("BUS-5", f"{ref}: {d.get('address')!r} isn't an address like 0x76", where)
            continue
        if address not in ADDRESSES:
            r.error("BUS-5", f"{ref}: 0x{address:02X} is reserved by the bus. A 7-bit address is 0x08 to 0x77: an 8-bit one "
                             f"from a datasheet is halved", where)
        if address in seen:
            r.error("BUS-5", f"{seen[address]} and {ref} both answer to 0x{address:02X}: set one's address pin, or put it on "
                             f"a bus of its own", where)
        seen[address] = ref


def judge_devices(r: GateResult, spec: dict, bus: dict, where: str) -> None:
    """The bus's signals are real, and its devices are the modules wired to it."""
    wiring, pins, modules = spec.get("wiring") or {}, pin_map(spec), modules_of(spec)
    nets = {c.get("signal"): c.get("pins") or [] for c in wiring.get("connections") or []}
    unknown = [bus[k] for k in ("sda", "scl") if bus.get(k) and bus[k] not in pins and bus[k] not in nets]
    for signal in unknown:
        r.error("ELEC-1", f"{bus.get('id')}: its signal {signal!r} isn't in the pin map", where)
    data_lines = [s for s in pins if _SDA.search(s)]
    sda = bus.get("sda") or (data_lines[0] if len(data_lines) == 1 else None)
    if sda is None and len(data_lines) > 1:
        r.unverified("ELEC-8", f"{bus.get('id')}: say which signals it uses (sda, scl): the pin map has "
                               f"{', '.join(data_lines)}", where)
    if not modules or sda not in nets or unknown:
        return
    mcu, refs = mcu_module_id(spec), {d.get("ref") for d in bus.get("devices") or []}
    wired = {qualify(p, mcu).split(":")[0] for p in nets[sda]} - {mcu}
    for mid in sorted(wired - refs):
        if not _NO_ADDRESS.search((modules.get(mid) or {}).get("name") or ""):
            r.error("BUS-5", f"{mid} is wired to {sda} and isn't in the bus's devices, so nobody checked its address", where)
    for ref in sorted(refs - wired - {mcu}):
        r.error("BUS-5", f"{ref} is in the bus's devices and isn't wired to {sda}", where)


def judge_pull_ups(r: GateResult, bus: dict, where: str) -> None:
    bid, pulls, vdd = bus.get("id"), bus.get("pullups_ohm"), number(bus, "vdd_V")
    speed, load = number(bus, "speed_kHz"), number(bus, "capacitance_pF")
    if pulls == []:
        r.error("BUS-4", f"{bid}: nothing pulls its lines up: add 4.7 kΩ from each line to its supply", where)
        return
    missing = absent(bus, "speed_kHz", "vdd_V", "capacitance_pF") + (["pullups_ohm"] if pulls is None else [])
    if missing:
        r.unverified("BUS-4", f"{bid}: {', '.join(missing)} missing. Count about {el.I2C_PF_PER_CHIP} pF for each chip and "
                              f"{el.I2C_PF_PER_CM} pF for each cm of wire, and every pull-up on one line, the modules' "
                              f"own too", where)
        return
    if el.i2c_rise_ns(speed) is None:
        r.unverified("BUS-4", f"{bid}: {speed:g} kHz is over 400, which this gate doesn't judge: use the parts' datasheets, "
                              f"or 400 kHz", where)
        return
    if load > el.I2C_MAX_PF:
        r.error("BUS-4", f"{bid}: {load:g} pF is over the bus's {el.I2C_MAX_PF} pF: shorten its wires, or split it", where)
        return
    total, low, high = el.parallel(pulls), el.i2c_min_ohm(vdd), el.i2c_max_ohm(load, speed)
    if total < low - EPS:
        r.error("BUS-4", f"{bid}: its pull-ups come to {total:,.0f} Ω together, and a chip can pull down {low:,.0f} Ω or "
                         f"more: take some off", where)
    elif total > high + EPS:
        extra = next((p for p in PULL_UPS if low <= el.parallel([*pulls, p]) <= high), None)
        r.error("BUS-4", f"{bid}: its pull-ups come to {total:,.0f} Ω, too weak for {speed:g} kHz with {load:g} pF (at most "
                         f"{high:,.0f} Ω): {f'add {extra / 1000:g} kΩ on each line, or ' if extra else ''}run it slower",
                where)
    else:
        r.info("BUS-4", f"{bid}: {total:,.0f} Ω of pull-up at {speed:g} kHz and {load:g} pF; "
                        f"{low:,.0f} to {high:,.0f} Ω works",
               where)


if __name__ == "__main__":
    sys.exit(main(run, NAME, __doc__))
