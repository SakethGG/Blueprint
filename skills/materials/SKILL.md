---
name: materials
description: How to choose the material of a printed, machined or bought part. Read at stage 2 when picking the process and at stage 4b before sizing anything, or when a part gets hot, wet, worn, sunlit or heavily loaded. Gives a choice table by situation, typical properties for filaments, metals and engineering plastics, how much weaker prints are across layers, and which materials must not touch each other.
---

# Materials: what to make it from

## Design thinking

Material choice is mostly **elimination**. Heat, sun, water, wear and the user's machine rule out most of the list in a minute, and the strongest of what's left is rarely the point. For the same shape, going from PLA to aluminium makes a part 30 times stiffer. Making a PLA part twice as deep makes it 8 times stiffer for almost no money. Fix the shape first, then see if the material still matters.

## Rules

- **MAT-1. Eliminate before you rank.** Go through temperature, sun, water, chemicals, wear, load over time, safety and the user's printer, in that order. Take the cheapest material that survives.
- **MAT-2. State why.** One line per part: "PETG: sits 10 mm from the regulator at 55 °C."
- **MAT-3. Prints are weaker across layers.** For pull across the layers, use the maker's Z-direction or interlayer figure. If there is none, take 50% of the flat-printed strength (PROOF-2). If the maker's figure is lower, use the maker's.
- **MAT-4. Stay 15 °C below softening.** The part's hottest spot in the worst ambient (PROOF-5) stays at least 15 °C under the heat deflection temperature. For PLA that means nothing over 40 °C under load.
- **MAT-5. Plastic creeps.** Under constant load, keep stress under a quarter of the printed yield strength, or it slowly gives way. Clamped joints, springs and press fits count as constant load.
- **MAT-6. Different metals touching, in the wet, eat each other.** Isolate them, or choose pairs that are close together ([below](#what-may-touch-what)).
- **MAT-7. Things that rub are made of different materials.** Steel on brass or POM, never steel on the same steel, or PLA on PLA.
- **MAT-8. Buy a common grade and size** (CNC-14). An exotic grade costs weeks.
- **MAT-9. For a proof, use the supplier's sheet** with its grade and temper (PROOF-4). The tables here are for choosing.
- **MAT-10. Food, skin and children.** Printed parts aren't food-safe: layers hold bacteria. Nothing with sharp or small loose parts for a small child. Bare nickel and some resins irritate skin.

## Choose by situation

| Situation | Choose | Not |
|---|---|---|
| Indoor case, jig, prototype | **PLA** | – |
| Near a warm regulator or motor, a car, a window | **PETG**, better ASA or ABS | PLA |
| Outdoors in the sun | **ASA** | PLA, ABS (yellows and turns brittle) |
| Clips, hinges, things that flex | **PETG**, nylon | PLA |
| Impact, drops | **PETG**, nylon, PC, TPU bumpers | PLA |
| Feet, seals, bumpers, grips | **TPU 95A** | – |
| Sliding, gears | **Nylon** or POM | PLA, ABS |
| Over 80 °C | **PC**, PA-CF, aluminium | PLA, PETG |
| Stiff and light, machined | **6061-T6 aluminium** | – |
| Strongest light metal | **7075-T6** | Where it will corrode or be welded |
| Sheet metal to bend | **5052-H32** | 6061-T6 (cracks at tight bends) |
| Shafts, pins, wear | **Steel**, ground or hardened | Aluminium |
| Wet, salty, food | **Stainless 304**, 316 for salt | Plain steel |
| Low friction, machined, electrically insulating | **POM (acetal)** | – |
| Thin, very stiff plates | **Carbon fibre plate** | Where it touches wires, antennas or bare aluminium |
| Clear window | **Polycarbonate** (tough), acrylic (clearer, brittle) | Printed "clear" plastic |
| Heat sinks and spreaders | **Aluminium** | – |

## Typical properties

### Filament, printed

| | PLA | PETG | ASA / ABS | PC | Nylon (PA) | TPU 95A |
|---|---|---|---|---|---|---|
| Density g/cm³ | 1.24 | 1.27 | 1.05–1.07 | 1.2 | 1.1 | 1.2 |
| Stiffness E, GPa | 2.2–2.4 | 1.5–1.6 | about 2 | about 2 | 1–2, falls when damp | under 0.1 |
| Yield, flat, MPa | 51 | 47 | 35–45 | 55–60 | 40–60 | – |
| Yield, on edge, MPa | 59 | 50 | – | – | – | – |
| Yield, across layers, MPa | 38, or 17 as interlayer adhesion | 30, or 18 as interlayer adhesion | often half | often half | better than most | good |
| Stretch at yield, flat | 2.9% | 5.1% | about 2–3% | about 5% | large | very large |
| Softens (HDT) °C | 55 | 68 | 85–100 | 110 | 70–180 by grade | – |
| Sun | Poor | Fair | **ASA good**, ABS poor | Fair | Poor | Fair |
| Prints | Easy | Easy, strings | Warps, needs an enclosure, fumes | Hard, needs heat | Must be dry | Slow |

PLA and PETG figures are Prusa's, from printed test bars at 100% infill. Two of its sheets give two different across-layer figures, from two different tests. **Use the lower one** until you've tested your own printer. The other columns are typical ranges: take the maker's sheet.

Your part has fewer walls and less infill than a test bar. Hence PROOF-2's margin of 3.

### Metals and engineering materials

| | Density g/cm³ | E, GPa | Yield, MPa | Expands, µm per m per °C | Conducts heat, W/m·K |
|---|---|---|---|---|---|
| Aluminium 6061-T6 | 2.70 | 68.9 | 276 | 23.6 | 167 |
| Aluminium 7075-T6 | 2.81 | 71.7 | 503 | 23.4 | 130 |
| Aluminium 5052-H32 | 2.68 | 70 | 193 | 23.8 | 138 |
| Aluminium, die cast (ADC12, A380) | 2.74 | 71 | 150 | about 22 | about 96 |
| Mild steel, cold drawn (1018) | 7.87 | 205 | 370 | 11.7 | 52 |
| Stainless 304 | 8.0 | 193 | 215 | 17.3 | 16 |
| Brass C360 | 8.5 | 97 | 125–310 by temper | 20.5 | 115 |
| POM (acetal) | 1.41 | 2.8–3.1 | 65 | about 110 | 0.3 |
| Polycarbonate sheet | 1.20 | 2.4 | 62 | about 68 | 0.2 |
| Acrylic sheet | 1.18 | 3.0 | brittle, about 70 at break | about 70 | 0.2 |
| FR4 | 1.85 | 18–24 | brittle | 14–17 in plane | 0.3 |
| Carbon fibre plate | 1.55 | 50–70 in plane | brittle: use the supplier's ultimate | about 2 | – |
| PLA, for comparison | 1.24 | 2.3 | 51 | about 68 | 0.13 |

**Reading the table:**

- All aluminium grades are equally stiff, and so are all steels. A stronger grade doesn't sag less.
- Die-cast aluminium is what motor faces and gearbox housings are made of. Threads in it hold about half of what they hold in 6061-T6, and a production casting can be weaker than the table's test bar.
- For weight: a deep aluminium section beats a shallow steel one at the same mass.
- Plastic grows 3–5 times as much as metal when it warms. A 200 mm PLA part grows 0.27 mm over 20 °C, and the steel rod inside it only 0.05 mm. Slot one end (TOL-9).
- Stainless conducts heat badly. It's a poor heat sink.

## What may touch what

| Pair | Dry, indoors | Outdoors or wet |
|---|---|---|
| Stainless screws in aluminium | Fine | Grease or isolate. Small screws in a big plate are the safer way round |
| Plain steel and aluminium | Fine | Coat both |
| Brass inserts in plastic | Fine | Fine |
| Carbon fibre and aluminium | Isolate with tape or a glass layer | Never bare: the aluminium corrodes fast |
| Copper and aluminium | Use a plated lug | Never bare |
| Threadlocker or solvent, and ABS, PC or acrylic | Avoid: they crack | Avoid |
| PVC cable and polystyrene or ABS | Avoid long contact: softener migrates | Avoid |

## Finishes

| Finish | On | For |
|---|---|---|
| As machined | Any metal | Hidden parts |
| Bead blast and clear anodise | Aluminium | Looks and touch. It adds about 5–25 µm: mask bearing bores and threads |
| Hard anodise | Aluminium | Wear. Adds 25–50 µm, half of it outward |
| Zinc plate | Steel | Indoor corrosion. Changes thread fit slightly |
| Powder coat | Steel, aluminium | Colour and weather. 60–120 µm thick: mask every fit and earth point |
| Sand, prime and paint | Prints | Looks. It hides layers and does nothing for strength |
| Clear epoxy | Prints | Splash resistance |

Anodising insulates. If the case is an electrical earth or a heat path, mask that spot.

## Worked example: a camera mount on a car dashboard

- **Heat:** a dashboard in the sun reaches 80 °C or more. PLA (55) and PETG (68) are out. ABS and ASA at about 95 °C keep the 15 °C margin MAT-4 asks for, just. PC passes easily.
- **Sun:** ABS is out. ASA stays.
- **Load:** a 200 g camera over bumps. With a deep, ribbed arm, stiffness is fine at E = 2 GPa.
- **Creep:** it hangs there all day in the heat. MAT-5 keeps the stress under a quarter of yield, about 9 MPa, and heat makes it worse, so aim for 3.
- **Machine:** ASA needs an enclosed printer. If the user has none, the choice is a print service or a machined 6061 arm. That's a cost question, so ask the user.

## Common mistakes

| Mistake | Fix |
|---|---|
| "Carbon-fibre-filled" chosen for strength | It adds stiffness and heat resistance, and often lowers strength across layers. It also wears brass nozzles out |
| A stronger alloy to stop bending | Same E. Change the shape |
| PLA motor mount | It works until the first long run |
| Designing to the filament maker's headline MPa | Use the printed, across-layer figure ÷ 3 |
| Nylon printed damp | Dry it. Then remember that it takes water up again and changes size |

## Sources

Read directly: Prusa's datasheets for Prusament PLA and PETG (density, stiffness, yield in three directions, stretch, heat deflection). The interlayer figures come from the 2022 sheets, as summarised in search results. The aluminium 6061 and 7075 values match [`multirotor.md`](../../rules/domains/multirotor.md) MR-13. Die-cast aluminium's 150 MPa is Dynacast's yield for ADC12, the weaker of the two alloys (it gives 160 for A380). The rest of that row is handbook values.

The other rows are typical handbook values for choosing between materials. **Don't cite them in a proof:** take the supplier's sheet (MAT-9).

## Your rules

<!-- Add your own material rules here, e.g.
- **MAT-U1.** Default filament: PETG, black, from my usual supplier.
-->
