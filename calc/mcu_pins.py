"""Which MCU pins are special: boot (strapping), flash, input-only, USB, serial console, ADC.

Read from Espressif's GPIO pages and hardware design guidelines for each chip,
and Raspberry Pi's Pico datasheet (December 2026). skills/microcontrollers
prints the same tables. The gate `electronics_values` uses judge() to catch a
pin map that would stop a board from booting (ELEC-6).
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field


def _span(*parts: int | tuple[int, int]) -> frozenset[int]:
    out: set[int] = set()
    for p in parts:
        out |= set(range(p[0], p[1] + 1)) if isinstance(p, tuple) else {p}
    return frozenset(out)


@dataclass(frozen=True)
class Chip:
    name: str
    gpio: frozenset[int]                             # the GPIO numbers that exist
    strapping: frozenset[int] = frozenset()          # read at reset to choose how the chip boots
    memory: frozenset[int] = frozenset()             # wired to the flash or PSRAM: never use
    memory_sometimes: frozenset[int] = frozenset()   # used for memory on some versions
    input_only: frozenset[int] = frozenset()
    usb: tuple[int, ...] = ()                        # D-, D+
    console: tuple[int, ...] = ()                    # TX, RX of the boot log and the loader
    adc: frozenset[int] = frozenset()                # readable at any time
    adc_no_wifi: frozenset[int] = frozenset()        # ADC2: not while Wi-Fi runs
    taken: dict[int, str] = field(default_factory=dict)  # pins the board itself uses
    notes: tuple[str, ...] = ()
    source: str = ""


_IDF = "docs.espressif.com, ESP-IDF GPIO page and hardware design guidelines"
ESP32 = Chip(
    "ESP32", _span((0, 19), (21, 23), (25, 27), (32, 39)), strapping=_span(0, 2, 5, 12, 15), memory=_span((6, 11)),
    memory_sometimes=_span(16, 17), input_only=_span((34, 39)), console=(1, 3), adc=_span((32, 39)),
    adc_no_wifi=_span(0, 2, 4, (12, 15), (25, 27)),
    notes=("GPIO34-39 have no internal pull-ups or pull-downs", "GPIO12 high at reset can stop it booting",
           "GPIO16 and 17 go to the PSRAM on WROVER modules"), source=_IDF)
ESP32_S2 = Chip(
    "ESP32-S2", _span((0, 21), (26, 46)), strapping=_span(0, 45, 46), memory=_span((26, 32)), input_only=_span(46),
    usb=(19, 20), console=(43, 44), adc=_span((1, 10)), adc_no_wifi=_span((11, 20)), source=_IDF)
ESP32_S3 = Chip(
    "ESP32-S3", _span((0, 21), (26, 48)), strapping=_span(0, 3, 45, 46), memory=_span((26, 32)),
    memory_sometimes=_span((33, 37)), usb=(19, 20), console=(43, 44), adc=_span((1, 10)),
    adc_no_wifi=_span((11, 20)),
    notes=("GPIO33-37 go to the memory on modules with octal PSRAM (R8 or R16 in the name)",
           "GPIO1-20 can pulse for about 60 µs at power-up: hold a gate or enable off with a resistor (MCU-7)"),
    source=_IDF)
ESP32_C3 = Chip(
    "ESP32-C3", _span((0, 21)), strapping=_span(2, 8, 9), memory=_span((12, 17)), usb=(18, 19), console=(21, 20),
    adc=_span((0, 4)), adc_no_wifi=_span(5),
    notes=("only GPIO0-5 can wake it from deep sleep",), source=_IDF)
ESP32_C6 = Chip(
    "ESP32-C6", _span((0, 30)), strapping=_span(4, 5, 8, 9, 15), memory=_span((24, 30)), usb=(12, 13),
    console=(16, 17), adc=_span((0, 6)),
    notes=("GPIO4 and 5 are MTMS and MTDI in the datasheet",), source=_IDF)
RP2040 = Chip("RP2040", _span((0, 29)), adc=_span((26, 29)),
              notes=("no GPIO is read at boot",), source="Raspberry Pi Pico datasheet")
PICO = Chip(
    "RP2040 on a Pico", _span((0, 29)), adc=_span((26, 28)),
    taken={23: "the regulator's mode (the radio, on a Pico W)", 24: "sensing USB power (the radio, on a Pico W)",
           25: "the board's LED (the radio, on a Pico W)", 29: "measuring the supply"},
    notes=("no GPIO is read at boot",), source="Raspberry Pi Pico datasheet")
CHIPS = (ESP32, ESP32_S2, ESP32_S3, ESP32_C3, ESP32_C6, RP2040, PICO)

_ESP = re.compile(r"ESP32[-_ ]?([A-Z]\d+)?(?!\d)", re.I)
_VARIANTS = {"S2": ESP32_S2, "S3": ESP32_S3, "C3": ESP32_C3, "C6": ESP32_C6,
             "": ESP32, "D0": ESP32, "U4": ESP32}  # ESP32-D0WD and ESP32-U4WDH are the classic chip
_PIN = re.compile(r"^(?:GPIO|IO|GP)_?(\d+)$", re.I)


def find(part: str) -> Chip | None:
    """The chip inside a part or board name: 'ESP32-S3-WROOM-1-N16R8' -> ESP32-S3. None when it isn't known."""
    text = part or ""
    if re.search(r"\bpico\b(?!\s*2)", text, re.I) and not re.search(r"esp32", text, re.I):
        return PICO
    if re.search(r"rp2040", text, re.I):
        return RP2040
    m = _ESP.search(text)
    return _VARIANTS.get((m.group(1) or "").upper()) if m else None


def pin_name(pin: str) -> str:
    """'mcu:IO21' and 'GP21' -> 'GPIO21'; any other name in capitals ('PA5')."""
    name = (pin or "").rsplit(":", 1)[-1].strip()
    m = _PIN.match(name)
    return f"GPIO{int(m.group(1))}" if m else name.upper()


# KiCad's ESP32 symbols name these pins by their job, often without the GPIO number: (which pair, which pin of it)
_JOB_NAMES = {"USB_D-": ("usb", 0), "USB_DM": ("usb", 0), "USB_DN": ("usb", 0), "USB_D+": ("usb", 1),
              "USB_DP": ("usb", 1), "TXD0": ("console", 0), "U0TXD": ("console", 0), "RXD0": ("console", 1),
              "U0RXD": ("console", 1)}


def symbol_pin_names(part: str, function: str) -> set[str]:
    """Every name of a schematic symbol's pin: 'TXD0/IO1' -> {'TXD0', 'GPIO1'}. A USB or serial pin drawn without its
    number also gets the GPIO it has on this chip: 'USB_D-' on an ESP32-S3 -> {'USB_D-', 'GPIO19'}."""
    names = {pin_name(word) for word in re.split(r"/|_(?=ADC\d)", function or "") if word.strip()}
    chip = find(part)
    if chip and not any(_PIN.match(name) for name in names):
        for name in names & set(_JOB_NAMES):
            pair, i = _JOB_NAMES[name]
            if getattr(chip, pair):
                names = names | {f"GPIO{getattr(chip, pair)[i]}"}
    return names


@dataclass(frozen=True)
class Remark:
    level: str    # "error": can't work. "strapping": needs a reason in interfaces.pin_notes. "warning"
    message: str


def memory_pins(chip: Chip, part: str) -> tuple[frozenset[int], frozenset[int]]:
    """(pins the memory uses for certain, pins it may use) for this version of the part."""
    if chip is ESP32:
        return (chip.memory | chip.memory_sometimes, frozenset()) if re.search("wrover", part, re.I) \
            else (chip.memory, frozenset())
    if chip is ESP32_S3 and re.search(r"R(8|16)(?!\d)", part, re.I):
        return chip.memory | chip.memory_sometimes, frozenset()
    return chip.memory, chip.memory_sometimes


_ANALOG = re.compile(r"ADC|ANALOG|VBAT|BATT|KNOB|POT|NTC|SENSE|_AIN", re.I)
_SERIAL = re.compile(r"TX|RX|UART|SERIAL|CONSOLE", re.I)
_USB = re.compile(r"USB|D\+|D-|_DP|_DM|_DN", re.I)


def judge(part: str, pin: str, direction: str | None = None, signal: str = "") -> list[Remark]:
    """What is wrong with using `pin` of `part` this way; empty when nothing is. The part must be known."""
    chip = find(part)
    if chip is None:
        raise ValueError(f"no pin table for {part!r}; known: {', '.join(c.name for c in CHIPS)}")
    m = _PIN.match(pin_name(pin))
    if not m:
        return [Remark("error", f"{pin!r} doesn't name a GPIO: write it as GPIO<number>")]
    n = int(m.group(1))
    name = f"GPIO{n}"
    if n not in chip.gpio:
        return [Remark("error", f"the {chip.name} has no {name}")]
    certain, maybe = memory_pins(chip, part)
    if n in certain:
        return [Remark("error", f"{name} is wired to the {chip.name}'s flash or PSRAM: using it stops the chip")]
    if n in chip.taken:
        return [Remark("error", f"{name} isn't free on this board: it's {chip.taken[n]}")]
    out: list[Remark] = []
    if direction in ("out", "io") and n in chip.input_only:
        out.append(Remark("error", f"{name} is input-only on the {chip.name}: it can't drive an output"))
    if n in chip.strapping:
        out.append(Remark("strapping", f"{name} is a strapping pin on the {chip.name}: its level at reset chooses "
                                       f"how the chip boots"))
    if n in maybe:
        out.append(Remark("warning", f"{name} goes to the memory on some {chip.name} modules: check that yours "
                                     f"leaves it free"))
    if n in chip.usb and not _USB.search(signal):
        out.append(Remark("warning", f"{name} is a USB data pin: using it gives up loading firmware over USB"))
    if n in chip.console and not _SERIAL.search(signal):
        out.append(Remark("warning", f"{name} is the serial console: the boot log will drive it at every reset"))
    if direction != "out" and _ANALOG.search(signal) and n not in chip.adc:
        out.append(Remark("warning", f"{name} is on ADC2, which can't be read while Wi-Fi runs" if n in chip.adc_no_wifi
                                     else f"{name} has no ADC, and {signal} sounds like a voltage to measure"))
    return out
