<!-- Generated from design/design_spec.json by `python -m generators.guide_docs`. Do not edit. -->

# Assembly guide: photo-turntable

Turns up to 3 kg at 0.5 to 5 rpm, or stops at 12, 24 or 36 equal angles and fires a camera

36 steps, about 240 minutes. Each step is one thing to do; the picture shows the build after it.

## What you need

| Part | Qty | BOM ref |
|---|---|---|
| M3 x 8 mm socket cap screws, stainless | 3 pack of 10 | SCREWS |
| M3 heat-set inserts, 6 mm long, 4.2 mm wide | 3 pack of 10 | INSERTS |
| M3 flat washer, 8 mm wide | 4 | WASHERS |
| 6005 ZZ ball bearing, 25 x 47 x 12 mm | 2 | BEARINGS |
| OLED display, 0.96 in, SSD1306, I2C, 4 pins | 1 | DISPLAY |
| PETG filament, 1.75 mm, 1 kg, white | 1 | PETG |
| PLA filament, 1.75 mm, 1 kg, white | 1 | PLA |
| NEMA 17 stepper motor, 17HS4401S, 40 mm, 1.7 A | 1 | MOTOR |
| GT2 belt, 6 mm wide, 200 mm closed loop | 1 | BELT |
| EC11 rotary encoder with push switch, 15 mm shaft | 1 | ENCODER |
| GT2 pulley, 20 teeth, 5 mm bore, for 6 mm belt | 1 | PULLEY |
| ERD PS-20 adapter, 12 V 2 A, 5.5 x 2.1 mm plug | 1 | ADAPTER |
| JST-XH cable, 4 pins, 30 cm | 1 | CABLE_MOTOR |
| JST-PH cable, 4 pins, 30 cm, one plug | 1 | CABLE_DISPLAY |
| JST-PH cable, 5 pins, 30 cm, one plug | 1 | CABLE_KNOB |
| Rubber feet, stick-on, 8 mm wide, 2.5 mm tall | 1 pack of 10 | FEET |
| Main board, factory-assembled: 5 made, 2 of them assembled | 1 pack of 2 | BOARD |

Tools: 3D printer, craft knife, soldering iron, 2.5 mm hex key, 1.5 mm hex key, medium threadlocker, wire stripper, multimeter, heat-shrink tube, 10 mm spanner, USB-C data cable, computer with PlatformIO, camera and its wired remote cable, weights: 3 kg and 5 kg (a litre of water is 1 kg), stopwatch, tape for two marks, solder.

## Safety

> **⚠ Disconnect the power before you touch the wiring.**

> **⚠ Hot: a soldering iron is around 300 °C. Hold the part, never the tip, and put the iron back in its stand.**

> **⚠ Pinch point: keep fingers clear when the parts close.**

> **⚠ Sharp: hold the part by its faces and cut away from your hand.**

## Steps

### Step 1: Print the eight parts

![Step 1](renders/S1.png)

Print them solid, lying as they come, as mechanical/print_settings.md says; the pictures' colours only tell the parts apart. Trim off any brim, and clear the strings from the spindle's belt teeth.

**Parts:**

- 1 × PETG filament, 1.75 mm, 1 kg, white (PETG)
- 1 × PLA filament, 1.75 mm, 1 kg, white (PLA)

**Tools:**

- 3D printer
- craft knife

> **⚠ Sharp: hold the part by its faces and cut away from your hand.**

### Step 2: Scrape the bearing seat flat

![Step 2](renders/S2.png)

In the top of the base, the step the bearing sits on was printed over air. Scrape it flat with the knife, until a bearing sits level on it.

**Tools:**

- craft knife

> **⚠ Sharp: hold the part by its faces and cut away from your hand.**

### Step 3: Press 11 inserts into the base

![Step 3](renders/S3.png)

Rest an insert on each hole and press it in with the iron until it's flush. Three go in the top, around the bearing seat, and eight in the underside, around the walls.

**Parts:**

- 11 × M3 heat-set inserts, 6 mm long, 4.2 mm wide (INSERTS)

**Tools:**

- soldering iron

> **⚠ Hot: a soldering iron is around 300 °C. Hold the part, never the tip, and put the iron back in its stand.**

### Step 4: Press 7 inserts into the spindle

![Step 4](renders/S4.png)

Four go in the wide end, for the platter, and three in the thin end. Let them cool for a minute before you touch them.

**Parts:**

- 7 × M3 heat-set inserts, 6 mm long, 4.2 mm wide (INSERTS)

**Tools:**

- soldering iron

> **⚠ Hot: a soldering iron is around 300 °C. Hold the part, never the tip, and put the iron back in its stand.**

### Step 5: Press 4 inserts into the cover

![Step 5](renders/S5.png)

They go in the tops of the four posts for the board. The posts are thin, so press gently and keep the iron upright.

**Parts:**

- 4 × M3 heat-set inserts, 6 mm long, 4.2 mm wide (INSERTS)

**Tools:**

- soldering iron

> **⚠ Hot: a soldering iron is around 300 °C. Hold the part, never the tip, and put the iron back in its stand.**

### Step 6: Press in the top bearing

![Step 6](renders/S6.png)

Push a bearing into its seat by hand, pressing only on its outer ring. It stops just above the surface.

**Parts:**

- 1 × 6005 ZZ ball bearing, 25 x 47 x 12 mm (BEARINGS)

### Step 7: Clamp the bearing

![Step 7](renders/S7.png)

Lay the retainer over the bearing and put in its three screws. Turn each until it's snug, then an eighth of a turn more: never tighter in plastic.

**Parts:**

- 3 × M3 x 8 mm socket cap screws, stainless (SCREWS)

**Tools:**

- 2.5 mm hex key

### Step 8: Hang the motor

![Step 8](renders/S8.png)

Hold the motor under the plate with its cable towards the back. Start four screws with washers from above, and leave them loose enough for the motor to slide.

**Parts:**

- 1 × NEMA 17 stepper motor, 17HS4401S, 40 mm, 1.7 A (MOTOR)
- 4 × M3 x 8 mm socket cap screws, stainless (SCREWS)
- 4 × M3 flat washer, 8 mm wide (WASHERS)

**Tools:**

- 2.5 mm hex key

### Step 9: Fit the spindle, belt and pulley together

![Step 9](renders/S9.png)

Loop the belt around the spindle's teeth and the pulley's. Lower both at once: the spindle into its bearing, and the pulley onto the motor's shaft, teeth on top.

**Parts:**

- 1 × GT2 belt, 6 mm wide, 200 mm closed loop (BELT)
- 1 × GT2 pulley, 20 teeth, 5 mm bore, for 6 mm belt (PULLEY)

### Step 10: Fix the pulley

![Step 10](renders/S10.png)

Set the pulley 1 mm above the plate, level with the belt. Tighten both of its small screws, one of them on the shaft's flat side if it has one.

**Tools:**

- 1.5 mm hex key

### Step 11: Slide on the spacer and the lower bearing

![Step 11](renders/S11.png)

Turn the base over onto a soft cloth. Slide the spacer onto the spindle, then the second bearing, until they touch.

**Parts:**

- 1 × 6005 ZZ ball bearing, 25 x 47 x 12 mm (BEARINGS)

### Step 12: Fit the end cap

![Step 12](renders/S12.png)

Put in its three screws, a little at a time and in turn. The spindle should turn freely, with no play up or down.

**Parts:**

- 3 × M3 x 8 mm socket cap screws, stainless (SCREWS)

**Tools:**

- 2.5 mm hex key

### Step 13: Tighten the belt

![Step 13](renders/S13.png)

Turn the base the right way up and slide the motor away from the spindle, until the belt gives about 2 mm under a light push. Tighten the four screws.

**Tools:**

- 2.5 mm hex key

### Step 14: Lock the motor's screws

![Step 14](renders/S14.png)

One at a time, take each screw out, put a small drop of threadlocker on the tip of its thread and tighten it again. Keep threadlocker off the plastic: it can crack it.

**Tools:**

- 2.5 mm hex key
- medium threadlocker

### Step 15: Solder the display's cable

![Step 15](renders/S15.png)

Plug the 4-wire cable into J6 on the board to see which wire is which, then unplug it. Solder each wire to the same name on the display: 3V3 goes to VCC.

**Parts:**

- 1 × OLED display, 0.96 in, SSD1306, I2C, 4 pins (DISPLAY)
- 1 × JST-PH cable, 4 pins, 30 cm, one plug (CABLE_DISPLAY)

**Tools:**

- soldering iron
- wire stripper

> **⚠ Hot: a soldering iron is around 300 °C. Hold the part, never the tip, and put the iron back in its stand.**

### Step 16: Solder the knob's cable

![Step 16](renders/S16.png)

Find each wire's name at J5. Solder A, GND and B to the row of three pins and SW to one of the pair; join the pair's other pin to GND, and cut the 3V3 wire off at its plug.

**Parts:**

- 1 × EC11 rotary encoder with push switch, 15 mm shaft (ENCODER)
- 1 × JST-PH cable, 5 pins, 30 cm, one plug (CABLE_KNOB)

**Tools:**

- soldering iron
- wire stripper

> **⚠ Hot: a soldering iron is around 300 °C. Hold the part, never the tip, and put the iron back in its stand.**

### Step 17: Find the motor's two coils

![Step 17](renders/S17.png)

Measure between the motor's wires in pairs. Two wires that read about 1.5 ohms are one coil, and the other two are the second.

**Tools:**

- multimeter

### Step 18: Solder the motor's cable

![Step 18](renders/S18.png)

Cut the motor's wires to 15 cm and the 4-wire cable in half, and solder one half on, under heat-shrink tube. One coil goes to the pins named A1 and A2, the other to B1 and B2.

**Parts:**

- 1 × JST-XH cable, 4 pins, 30 cm (CABLE_MOTOR)

**Tools:**

- soldering iron
- wire stripper
- heat-shrink tube

> **⚠ Hot: a soldering iron is around 300 °C. Hold the part, never the tip, and put the iron back in its stand.**

### Step 19: Slide in the display

![Step 19](renders/S19.png)

Turn the base over again. Slide the display into the pocket behind the window, pins first and glass outwards, until it stops.

### Step 20: Fit the encoder

![Step 20](renders/S20.png)

Push its threaded neck through the hole beside the window, from the inside. Put its washer and nut on from the outside and tighten them.

**Tools:**

- 10 mm spanner

### Step 21: Push on the knob

![Step 21](renders/S21.png)

Press it straight onto the shaft, and stop 1.5 mm from the case so that it can still be pushed in.

### Step 22: Screw the board to the cover

![Step 22](renders/S22.png)

Lay the board on its four posts, sockets over the cover's three tabs. Put a screw in each corner, just snug.

**Parts:**

- 1 × Main board, factory-assembled: 5 made, 2 of them assembled (BOARD)
- 4 × M3 x 8 mm socket cap screws, stainless (SCREWS)

**Tools:**

- 2.5 mm hex key

### Step 23: Check the board for shorts

![Step 23](renders/S23.png)

Before any power, measure from the pad marked GND to the pads marked 12V and 3V3. Each should climb above 100 ohms: if one stays under 10, stop.

**Tools:**

- multimeter

### Step 24: Switch the board on for the first time

![Step 24](renders/S24.png)

With nothing else plugged in, connect the 12 V adapter. The POWER light comes on, nothing gets hot, and the pad marked 3V3 reads 3.2 to 3.4 V.

**Parts:**

- 1 × ERD PS-20 adapter, 12 V 2 A, 5.5 x 2.1 mm plug (ADAPTER)

**Tools:**

- multimeter

### Step 25: Load the firmware

![Step 25](renders/S25.png)

Connect USB-C to your computer, hold BOOT, tap RESET and let go of BOOT. Then run pio run -t upload in the firmware folder, as FLASHING.md says.

**Tools:**

- USB-C data cable
- computer with PlatformIO

### Step 26: Plug in the motor, the knob and the display

![Step 26](renders/S26.png)

Unplug the adapter first: a motor plugged into a live board can kill its driver. The motor goes to J4, the knob to J5 and the display to J6.

> **⚠ Disconnect the power before you touch the wiring.**

### Step 27: Try it before you close it

![Step 27](renders/S27.png)

Stand the base on its side, so the spindle is free, and connect the adapter. The display lists Display ok, Motor driver ok and Knob at rest ok, then VIDEO; press the knob, and the spindle turns.

> **⚠ Pinch point: keep fingers clear when the parts close.**

### Step 28: Lay the wires

![Step 28](renders/S28.png)

Unplug both cables and turn the base over. Lay the wires around the bearing tube, whose end turns, and keep them off the motor.

> **⚠ Disconnect the power before you touch the wiring.**

### Step 29: Close the case

![Step 29](renders/S29.png)

Lower the cover on, its ring around the bearing tube and its sockets in the three notches. Check that no wire is caught, and put in its eight screws.

**Parts:**

- 8 × M3 x 8 mm socket cap screws, stainless (SCREWS)

**Tools:**

- 2.5 mm hex key

> **⚠ Pinch point: keep fingers clear when the parts close.**

### Step 30: Stick on the feet

![Step 30](renders/S30.png)

Wipe the cover clean and press one foot near each corner.

**Parts:**

- 4 × Rubber feet, stick-on, 8 mm wide, 2.5 mm tall (FEET)

### Step 31: Fit the platter

![Step 31](renders/S31.png)

Stand the turntable up, set the platter's hub in the spindle and turn it until the holes line up. Tighten its four screws in a cross pattern, just snug.

**Parts:**

- 4 × M3 x 8 mm socket cap screws, stainless (SCREWS)

**Tools:**

- 2.5 mm hex key

### Step 32: Load firmware through the closed case

![Step 32](renders/S32.png)

Connect the adapter and USB-C at the back, and run pio run -t upload again. It needs no buttons this time.

**Tools:**

- USB-C data cable
- computer with PlatformIO

### Step 33: Run the full self-test

![Step 33](renders/S33.png)

Hold the knob while you connect the adapter, until the list starts. It turns the platter 30 degrees and back, fires the camera once, and every line says ok.

**Tools:**

- camera and its wired remote cable

### Step 34: Lean on it

![Step 34](renders/S34.png)

Put 3 kg in the middle and hang 5 kg from the rim for a minute. Nothing cracks, and afterwards the platter still turns freely.

**Tools:**

- weights: 3 kg and 5 kg (a litre of water is 1 kg)

### Step 35: Time ten turns

![Step 35](renders/S35.png)

With 3 kg on it, set 5.0 rpm and start it. Ten turns take 120 seconds, give or take 2.

**Tools:**

- stopwatch

### Step 36: Take a turn of photos

![Step 36](renders/S36.png)

Put a tape mark on the rim in line with one on the base. Hold the knob for PHOTO, choose 24 stops and start: it takes 24 photos, and the marks line up again within 1.6 mm.

**Tools:**

- camera and its wired remote cable
- tape for two marks

## Troubleshooting

| Problem | What to do |
|---|---|
| Nothing lights up | Look at the POWER light on the board. If it's off, check the adapter's plug: 12 V, 5.5 x 2.1 mm, centre positive. |
| The display stays dark, but the POWER light is on | Check plug J6, and that its wires go to the same names on the display. Some displays have VCC and GND the other way round. |
| Motor driver FAIL | The driver answers only when it has 12 V. Measure the pad marked 12V: it should read 11.4 to 12.6 V. |
| The motor hums and doesn't turn | The two coils are mixed up. Unplug the adapter, then find the pairs again with a multimeter: about 1.5 ohms means one coil. |
| The platter turns the wrong way | Unplug the adapter and swap the two wires of one coil. |
| The knob counts backwards | Swap the wires on the encoder's two outer pins, A and B. |
| One step on the display takes two clicks of the knob | Your encoder gives two counts a click. Set COUNTS_PER_CLICK to 2 in firmware/src/main.cpp and load the firmware again. |
| The display goes dim | That's normal: after a minute at rest it dims and the motor switches off. Turn or press the knob. |
| The photos are blurred | The platter waits 1.1 seconds from the shutter's press. For longer exposures, raise SAVE_MS in firmware/include/turntable.h. |
| The computer finds no port | Use a USB-C cable that carries data, and plug in the 12 V adapter: USB doesn't power the board. The very first time, use BOOT and RESET. |
| It jerks, or stops short of a full turn | The belt is loose, or a string of plastic sits in the spindle's teeth. Clean the teeth and tighten the belt again. |
| The camera doesn't fire | Check the cable suits your camera: the plug's tip is the shutter, its ring the focus and its sleeve is common to both. |
| An insert went in crooked | Warm it again with the iron and straighten it before the plastic cools. |
