"""Mechanical tables and formulas: threads, inserts, bearings, beams, fits.

Each table is the one its design skill prints (tests/test_skills.py compares
them), and each formula is the one the skill teaches. Lengths are mm, forces N,
stresses MPa, moments N·mm. The gates `joints`, `bearings` and
`running_gaps` import this file.
"""
from __future__ import annotations

import math
import re
from dataclasses import dataclass


# --------------------------------------------------------------------------
# Room around what moves (skills/layout)
# --------------------------------------------------------------------------
RUNNING_GAP = 1.0   # from a moving part to anything fixed, over what sag, tilt and play can shift it
CABLE_GAP = 5.0     # from a moving part to a cable, unless a wall stands between


# --------------------------------------------------------------------------
# Screws (skills/fasteners)
# --------------------------------------------------------------------------
@dataclass(frozen=True)
class Screw:
    d: float
    pitch: float
    clearance: tuple[float, float, float]  # close, normal, loose (ISO 273)
    tap_drill: float
    counterbore: float
    pilot: float | None                    # hole for a screw that cuts its own thread in plastic
    head: tuple[float, float]              # socket cap: diameter, height
    nut: tuple[float, float]               # hex nut: across flats, height
    washer: tuple[float, float]            # outside diameter, thickness

    @property
    def stress_area(self) -> float:
        return math.pi / 4 * (self.d - 0.9382 * self.pitch) ** 2


SCREWS: dict[str, Screw] = {
    "M2": Screw(2, 0.4, (2.2, 2.4, 2.6), 1.6, 4.4, 1.6, (3.8, 2), (4, 1.6), (5, 0.3)),
    "M2.5": Screw(2.5, 0.45, (2.7, 2.9, 3.1), 2.05, 5.5, 2.1, (4.5, 2.5), (5, 2.0), (6, 0.5)),
    "M3": Screw(3, 0.5, (3.2, 3.4, 3.6), 2.5, 6.5, 2.5, (5.5, 3), (5.5, 2.4), (7, 0.5)),
    "M4": Screw(4, 0.7, (4.3, 4.5, 4.8), 3.3, 8, 3.4, (7, 4), (7, 3.2), (9, 0.8)),
    "M5": Screw(5, 0.8, (5.3, 5.5, 5.8), 4.2, 10, 4.3, (8.5, 5), (8, 4.7), (10, 1.0)),
    "M6": Screw(6, 1.0, (6.4, 6.6, 7.0), 5.0, 11, None, (10, 6), (10, 5.2), (12, 1.6)),
    "M8": Screw(8, 1.25, (8.4, 9.0, 10.0), 6.8, 15, None, (13, 8), (13, 6.8), (16, 1.6)),
    "M10": Screw(10, 1.5, (10.5, 11.0, 12.0), 8.5, 18, None, (16, 10), (16, 8.4), (20, 2.0)),
}
DEFAULT_SIZES = ("M2", "M2.5", "M3")       # R7: always allowed
LARGER_SIZES = ("M4", "M5", "M6", "M8")    # R7: with a proof, or where a bought part's holes need them
STOCK_LENGTHS = (4, 5, 6, 8, 10, 12, 16, 20, 25, 30, 35, 40, 45, 50)
PROOF_STRESS = {"8.8": 580.0, "A2-70": 450.0, "4.8": 290.0}  # MPa; 4.8 is an unmarked hobby screw
SHEAR_OF_YIELD = 0.577   # a ductile metal shears at this part of its yield strength (von Mises)


@dataclass(frozen=True)
class Insert:
    """A brass heat-set insert (ruthex and CNC Kitchen; the insert's datasheet wins)."""
    length: float
    short: float
    od: float
    hole: float
    wall: float
    boss_od: float


INSERTS: dict[str, Insert] = {
    "M2": Insert(4.0, 3.0, 3.6, 3.2, 1.3, 6),
    "M2.5": Insert(5.7, 4.0, 4.6, 4.0, 1.6, 7.5),
    "M3": Insert(5.7, 3.0, 4.6, 4.0, 1.6, 8),
    "M4": Insert(8.1, 4.0, 6.3, 5.6, 2.1, 10),
    "M5": Insert(9.5, 5.8, 7.1, 6.4, 2.6, 12),
}
NYLON_NUT = {"M3": 4.0, "M4": 5.0, "M5": 5.0, "M6": 6.0}  # height of a nylon-insert nut
INSERT_ROOM = 1.0        # mm of hole under an insert, for the plastic it pushes down
INSERT_ENGAGED = 0.9     # the least part of an insert's length a screw fills (FAST-10)
LAYER_STRENGTH = 17.0    # MPa between PLA layers, from Prusa's sheet
INTO = ("heat_set_insert", "nut", "tapped", "self_cut")
SCREW_NAME = re.compile(r"\b(M\d+(?:\.\d+)?)\s*[x×]\s*(\d+(?:\.\d+)?)\b", re.I)

_PLASTIC = re.compile(r"\b(pla|petg|pet|abs|asa|pc|pa\d*|nylon|tpu|pom|acetal|delrin|hdpe|pp|pvc|acrylic|pmma|"
                      r"polycarbonate|plastic|resin)\b", re.I)
_STEEL = re.compile(r"steel|stainless|\b(1018|1045|c45|304|316)\b", re.I)


def is_plastic(material: str) -> bool:
    return bool(_PLASTIC.search(material or ""))


def is_steel(material: str) -> bool:
    return bool(_STEEL.search(material or ""))


def in_plastic(into: str, material: str = "") -> bool:
    """The thread itself is cut in plastic: by the screw, or tapped into a plastic part."""
    return into == "self_cut" or into == "tapped" and is_plastic(material)


def parse_screw(text: str) -> tuple[str, float] | None:
    """'M3x8 socket cap screw' -> ('M3', 8.0)."""
    m = SCREW_NAME.search(text or "")
    return (m.group(1).upper(), float(m.group(2))) if m else None


def thread_length(size: str, into: str) -> float | None:
    """The thread's length when the design doesn't give it: a standard insert, a standard nut."""
    if into == "heat_set_insert":
        return INSERTS[size].length if size in INSERTS else None
    return SCREWS[size].nut[1] if into == "nut" else None


def engagement_needed(size: str, into: str, thread_mm: float | None = None, material: str = "",
                      duty: str = "structural", bought: bool = False) -> float:
    """FAST-10: the least length of thread the screw must fill. `bought`: a bought part's own hole, as deep as it is."""
    d = SCREWS[size].d
    if into in ("heat_set_insert", "nut"):
        length = thread_mm or thread_length(size, into) or 1.5 * d
        return length * (INSERT_ENGAGED if into == "heat_set_insert" else 1.0)
    if in_plastic(into, material):
        return (1.0 if duty == "retention" else 2.0) * d
    return (1.0 if bought or is_steel(material) else 1.5) * d


def tip_clearance(size: str) -> float:
    """FAST-11: two thread pitches past the screw's tip, never under 0.5 mm."""
    return max(2 * SCREWS[size].pitch, 0.5)


def grips(size: str, depth_mm: float, need_mm: float) -> list[tuple[int, tuple[float, float]]]:
    """For a threaded hole nobody can deepen, such as a motor's: each stock length, and the grips it suits."""
    reach = depth_mm - tip_clearance(size)  # as far in as the tip may go
    if reach < need_mm - 1e-9:
        return []
    return [(n, (max(0.0, n - reach), n - need_mm)) for n in STOCK_LENGTHS if n > need_mm]


def own_hole_fix(size: str, grip_mm: float, depth_mm: float, need_mm: float) -> str:
    """What to change when a screw doesn't suit a bought part's own hole: the grip or the length, never the hole."""
    fits = grips(size, depth_mm, need_mm)
    if not fits:
        return (f"the part's own {depth_mm:g} mm of thread is too shallow for {need_mm:.3g} mm of engagement and "
                f"{tip_clearance(size):g} mm to spare: hold it another way")
    inside = next((n for n, (low, high) in fits if low - 1e-9 <= grip_mm <= high + 1e-9), None)
    if inside:
        return f"use an {size}x{inside:g}"
    near = [f for f in fits if f[1][1] < grip_mm][-1:] + [f for f in fits if f[1][0] > grip_mm][:1]
    say = [f"{low:.3g} to {high:.3g} mm with an {size}x{n:g}" if high - low > 1e-9 else f"{low:.3g} mm with an {size}x{n:g}"
           for n, (low, high) in near]
    return f"the hole is the bought part's own, so clamp {', or '.join(say)}: a counterbore or a washer sets it"


def edge_needed(size: str, into: str, duty: str = "structural", material: str = "") -> float:
    """FAST-6: from the hole's centre to the nearest free edge, the boss's own side included."""
    d = SCREWS[size].d
    if into == "heat_set_insert":
        return INSERTS[size].boss_od / 2 if size in INSERTS else 1.4 * d
    if in_plastic(into, material) and duty == "retention":
        return 1.0 * d
    return 1.5 * d


def span_allowed(thickness_mm: float, gasket: bool = False) -> float:
    """FAST-9: the longest gap between neighbouring screws before the plate gapes."""
    return (10 if gasket else 35) * thickness_mm


def insert_pullout(size: str, length_mm: float, layer_MPa: float = LAYER_STRENGTH) -> float:
    """NASA RP-1228's pull-out, P = pi d tau L / 3, on the plastic round the insert."""
    return math.pi * INSERTS[size].od * 0.6 * layer_MPa * length_mm / 3


def self_cut_pullout(size: str, length_mm: float, layer_MPa: float = LAYER_STRENGTH) -> float:
    return math.pi * SCREWS[size].d * 0.6 * layer_MPa * length_mm / 3


def proof_load(size: str, grade: str = "A2-70") -> float:
    return PROOF_STRESS[grade] * SCREWS[size].stress_area


def thread_strip(size: str, length_mm: float, yield_MPa: float) -> float:
    """What pulls the thread out of a tapped hole: the same formula, on the thread's pitch diameter."""
    s = SCREWS[size]
    return math.pi * (s.d - 0.6495 * s.pitch) * SHEAR_OF_YIELD * yield_MPa * length_mm / 3


def prying_pull(force_N: float, arm_mm: float, heights_mm: list[float]) -> float:
    """The pull on the furthest screw when a force pries a part round its edge: F a y_max / sum(y^2)."""
    return force_N * arm_mm * max(heights_mm) / sum(y * y for y in heights_mm)


# --------------------------------------------------------------------------
# Bearings (skills/bearings), data from SKF
# --------------------------------------------------------------------------
@dataclass(frozen=True)
class Bearing:
    name: str
    bore: float
    od: float
    width: float
    C: float               # dynamic rating, N
    C0: float              # static rating, N
    limit_rpm: float
    shaft_shoulder: float  # d_a: the smallest shaft shoulder
    housing_shoulder: float
    fillet: float


def _b(name: str, bore: float, od: float, width: float, c_kN: float, c0_kN: float, rpm: float, da: float, Da: float,
       ra: float) -> Bearing:
    return Bearing(name, bore, od, width, c_kN * 1000, c0_kN * 1000, rpm, da, Da, ra)


BEARINGS: dict[str, Bearing] = {b.name: b for b in (
    _b("623", 3, 10, 4, 0.54, 0.18, 80_000, 4.2, 8.8, 0.1),
    _b("624", 4, 13, 5, 0.936, 0.29, 67_000, 5.8, 11.2, 0.2),
    _b("625", 5, 16, 5, 1.14, 0.38, 60_000, 7.4, 13.6, 0.3),
    _b("626", 6, 19, 6, 2.34, 0.95, 50_000, 8.4, 16.6, 0.3),
    _b("608", 8, 22, 7, 3.45, 1.37, 48_000, 10, 20, 0.3),
    _b("6000", 10, 26, 8, 4.75, 1.96, 40_000, 12, 24, 0.3),
    _b("6001", 12, 28, 8, 5.4, 2.36, 38_000, 14, 26, 0.3),
    _b("6002", 15, 32, 9, 5.85, 2.85, 32_000, 17, 30, 0.3),
    _b("6003", 17, 35, 10, 6.37, 3.25, 28_000, 19, 33, 0.3),
    _b("6004", 20, 42, 12, 9.95, 5.0, 24_000, 23.2, 38.8, 0.6),
    _b("6005", 25, 47, 12, 11.9, 6.55, 20_000, 28.2, 43.8, 0.6),
    _b("61800", 10, 19, 5, 1.72, 0.83, 48_000, 12, 17, 0.3),
    _b("61801", 12, 21, 5, 1.74, 0.915, 43_000, 14, 19, 0.3),
    _b("61802", 15, 24, 5, 1.9, 1.1, 38_000, 17, 22, 0.3),
    _b("61803", 17, 26, 5, 2.03, 1.27, 34_000, 19, 24, 0.3),
    _b("61804", 20, 32, 7, 4.03, 2.32, 28_000, 22, 30, 0.3),
    _b("61805", 25, 37, 7, 4.36, 2.6, 24_000, 27, 35, 0.3),
)}
UNBRANDED = 0.7          # the part of SKF's ratings to expect of a cheap bearing
STATIC_MARGIN = 1.5      # BRG-5
AXIAL_LIMIT = 0.25       # of C0, for a load along the shaft
_DESIGNATION = re.compile(r"^\s*[A-Z]{0,3}\s*(\d{3,5})(.*)$", re.I)
_AXIAL_TABLE = ((0.172, 0.19, 2.30), (0.345, 0.22, 1.99), (0.689, 0.26, 1.71), (1.03, 0.28, 1.55), (1.38, 0.30, 1.45),
                (2.07, 0.34, 1.31), (3.45, 0.38, 1.15), (5.17, 0.42, 1.04), (6.89, 0.44, 1.00))  # f0 Fa/C0, e, Y


def bearing_of(designation: str) -> Bearing | None:
    """'608-2RS' or 'F608ZZ' -> the 608; '6800' is sold as '61800'. None when it isn't in the table."""
    m = _DESIGNATION.match(designation or "")
    if not m:
        return None
    number = m.group(1)
    if re.fullmatch(r"68\d\d", number):
        number = "618" + number[2:]
    return BEARINGS.get(number)


def speed_factor(designation: str) -> float:
    """Contact seals halve the speed limit, metal shields take a fifth off it."""
    m = _DESIGNATION.match(designation or "")
    suffix = m.group(2).upper() if m else ""
    if re.search(r"RS|DDU|LLU", suffix):
        return 0.5
    return 0.8 if "Z" in suffix else 1.0


def equivalent_load(radial_N: float, axial_N: float, C0: float, bore_mm: float) -> float:
    """P = 0.56 Fr + Y Fa, or Fr while the axial share is small."""
    if axial_N <= 0:
        return radial_N
    f0 = 8 if bore_mm <= 5 else 13
    x = f0 * axial_N / C0
    rows = _AXIAL_TABLE
    if x <= rows[0][0]:
        e, y = rows[0][1:]
    elif x >= rows[-1][0]:
        e, y = rows[-1][1:]
    else:
        lo, hi = next((a, b) for a, b in zip(rows, rows[1:]) if a[0] <= x <= b[0])
        t = (x - lo[0]) / (hi[0] - lo[0])
        e, y = lo[1] + t * (hi[1] - lo[1]), lo[2] + t * (hi[2] - lo[2])
    if radial_N > 0 and axial_N / radial_N <= e:
        return radial_N
    return max(radial_N, 0.56 * radial_N + y * axial_N)


def static_load(radial_N: float, axial_N: float) -> float:
    return max(radial_N, 0.6 * radial_N + 0.5 * axial_N)


def life_hours(C: float, P: float, rpm: float) -> float:
    """L10h, the hours 90% of bearings reach."""
    if P <= 0 or rpm <= 0:
        return math.inf
    return (C / P) ** 3 * 1e6 / (60 * rpm)


def overhung(force_N: float, overhang_mm: float, spacing_mm: float) -> tuple[float, float]:
    """The load on the near and the far bearing from a force that hangs outside them."""
    return force_N * (overhang_mm + spacing_mm) / spacing_mm, force_N * overhang_mm / spacing_mm


def bushing_pv(force_N: float, bore_mm: float, length_mm: float, rpm: float) -> tuple[float, float]:
    """A bushing's pressure (MPa, over its projected area) and sliding speed (m/s)."""
    return force_N / (bore_mm * length_mm), math.pi * bore_mm * rpm / 60_000


# --------------------------------------------------------------------------
# Materials (skills/materials) and structure (skills/structure)
# --------------------------------------------------------------------------
@dataclass(frozen=True)
class Material:
    name: str
    E: float               # MPa
    strength: float        # MPa: yield; for a print, the printed specimen's lower figure, along the layers
    plastic: bool = False


MATERIALS: dict[str, Material] = {m.name.lower(): m for m in (
    Material("PLA", 2300, 51, True), Material("PETG", 1500, 47, True), Material("ASA", 2000, 35, True),
    Material("ABS", 2000, 35, True), Material("PC", 2000, 55, True), Material("Nylon", 1000, 40, True),
    Material("POM", 2800, 65, True), Material("6061-T6", 68_900, 276), Material("7075-T6", 71_700, 503),
    Material("5052-H32", 70_000, 193), Material("die-cast aluminium", 71_000, 150), Material("1018", 205_000, 370),
    Material("304", 193_000, 215),
)}
MATERIAL_NAMES = dict.fromkeys(("die-cast", "die cast", "adc12", "a380", "a383"), "die-cast aluminium")
ACROSS_LAYERS = 0.5      # PROOF-2: the part of a print's strength left across its layers


def material_of(name: str) -> Material:
    text = (name or "").lower()
    for key in sorted([*MATERIALS, *MATERIAL_NAMES], key=len, reverse=True):
        if key in text:
            return MATERIALS[MATERIAL_NAMES.get(key, key)]
    raise ValueError(f"no data for material {name!r}; known: {', '.join(m.name for m in MATERIALS.values())}. "
                     "Give its stiffness and strength from its datasheet instead")


def inertia_rect(width: float, depth: float) -> float:
    return width * depth ** 3 / 12


def inertia_round(d: float, inner: float = 0.0) -> float:
    return math.pi * (d ** 4 - inner ** 4) / 64


def inertia_ribbed(width: float, depth: float, ribs: int, rib_t: float, rib_h: float) -> tuple[float, float]:
    """A plate with ribs on one face: its second moment of area, and how far its outer edge is from the middle line."""
    plate, rib, rib_middle = width * depth, ribs * rib_t * rib_h, depth + rib_h / 2
    middle = (plate * depth / 2 + rib * rib_middle) / (plate + rib)
    inertia = (inertia_rect(width, depth) + plate * (middle - depth / 2) ** 2
               + inertia_rect(ribs * rib_t, rib_h) + rib * (rib_middle - middle) ** 2)
    return inertia, max(middle, depth + rib_h - middle)


def area_round(d: float, inner: float = 0.0) -> float:
    return math.pi * (d ** 2 - inner ** 2) / 4


RIB_LEAST = 1.2          # mm: the thinnest rib on a print (STR-5)
RIB_SHARE = 0.7          # of the plate's thickness, for a print's rib; a machined one is as thick as its plate
RIB_TALLEST_PRINT = 5.0  # times the plate's thickness
RIB_TALLEST_METAL = 4.0  # times the rib's own thickness (CNC-6)
RIB_GAP = 2.0            # times the plate's thickness
BEAMS = {  # case: (moment = F L x this, sag = F L^3 / (this x E I))
    "arm_tip": (1.0, 3.0), "arm_spread": (0.5, 8.0), "supported_middle": (0.25, 48.0),
    "supported_spread": (0.125, 384 / 5), "clamped_middle": (0.125, 192.0),
}
END_FIXITY = {"pivoted": 1.0, "clamped": 0.65, "post": 2.1}  # K in Euler's formula


def critical_load(E: float, strength: float, I: float, area: float, length: float, k: float) -> float:
    """What a strut buckles at: Euler when it's slender, Johnson when it's short."""
    slenderness = k * length / math.sqrt(I / area)
    if slenderness >= math.sqrt(2 * math.pi ** 2 * E / strength):
        return math.pi ** 2 * E * I / (k * length) ** 2
    return area * (strength - (strength * slenderness / (2 * math.pi)) ** 2 / E)


# --------------------------------------------------------------------------
# Snap fits (skills/joints), shafts and drives (skills/shafts-and-drives)
# --------------------------------------------------------------------------
SNAP_STRAIN = {"PLA": (2.0, 1.2), "PETG": (3.6, 2.1), "PC": (4.0, 2.4), "PC/ABS": (2.5, 1.5)}  # %: once, repeatedly
SHAFT_SIZES = (3, 4, 5, 6, 8, 10, 12, 15, 17, 20, 25)
SHAFT_YIELD = 350.0      # MPa: ordinary ground steel rod
SHAFT_STRESS = {  # K_b in bending, K_t in torsion
    "plain": (1.0, 1.0), "shoulder": (1.7, 1.5), "sharp_shoulder": (2.7, 2.2), "keyway": (2.1, 3.0),
    "circlip": (5.0, 3.0),
}
STEEL_G = 79_300.0       # MPa, music wire


def shaft_diameter(moment_Nmm: float, torque_Nmm: float, yield_MPa: float, margin: float, feature: str) -> float:
    kb, kt = SHAFT_STRESS[feature]
    combined = math.sqrt(4 * (kb * moment_Nmm) ** 2 + 3 * (kt * torque_Nmm) ** 2)
    return (16 * margin / (math.pi * yield_MPa) * combined) ** (1 / 3)


def belt_wrap(small_d: float, big_d: float, centre: float) -> float:
    """Degrees of the small pulley the belt touches."""
    return 180 - 2 * math.degrees(math.asin((big_d - small_d) / (2 * centre)))


# --------------------------------------------------------------------------
# Fits (skills/tolerances-and-fits) and seals (skills/environment)
# --------------------------------------------------------------------------
# up to this size: (H7 upper, then lower and upper of each shaft), micrometres
ISO_FITS = {
    6: {"H7": 12, "g6": (-12, -4), "h6": (-8, 0), "k6": (1, 9), "p6": (12, 20)},
    10: {"H7": 15, "g6": (-14, -5), "h6": (-9, 0), "k6": (1, 10), "p6": (15, 24)},
    18: {"H7": 18, "g6": (-17, -6), "h6": (-11, 0), "k6": (1, 12), "p6": (18, 29)},
    30: {"H7": 21, "g6": (-20, -7), "h6": (-13, 0), "k6": (2, 15), "p6": (22, 35)},
    50: {"H7": 25, "g6": (-25, -9), "h6": (-16, 0), "k6": (2, 18), "p6": (26, 42)},
}
FIT_USE = {"g6": "slides, no rattle", "h6": "goes together by hand, just", "k6": "a tap with a soft hammer",
           "p6": "an arbor press"}
PRINT_FITS = {"snug": 0.1, "sliding": 0.2, "free": 0.3, "loose": 0.4, "printed_in_place": 0.76}  # mm per side
ORINGS = {1.78: ((1.27, 1.37), (2.57, 2.72)), 2.62: ((1.88, 2.03), (3.45, 3.61)), 3.53: ((2.57, 2.72), (4.50, 4.75))}


def lid_bow(push_N_mm: float, span: float, E: float, width: float, thickness: float) -> float:
    """How far a strip of lid lifts between two screws under a seal's push."""
    return push_N_mm * span ** 4 / (384 * E * inertia_rect(width, thickness))
