# Load the firmware

You need the turntable, its 12 V adapter, a USB-C **data** cable and a computer with [PlatformIO](https://platformio.org/install). There's no driver to install: the chip has its own USB port.

1. **Plug in the 12 V adapter.** USB carries only data on this board and doesn't power it.
2. Plug the USB-C cable into the back and into your computer.
3. In this folder, run:

   ```bash
   pio run -t upload
   ```

4. The turntable restarts and tests itself. The display lists **Display ok, Motor driver ok, Knob at rest ok**, then shows `VIDEO`.

**The very first time,** the chip may not show up as a port. The two buttons are on the board, so do this before you close the case: hold **BOOT**, press and let go of **RESET**, let go of **BOOT**, then run the command again. After that it works through the socket at the back.

## The full self-test

Hold the knob down while you plug in the 12 V adapter, until the display starts its list. It also turns the platter 30° and back, and fires the camera once.

To read the same results on the computer: `pio device monitor`

| It says | Look at |
|---|---|
| No display at all | The 4-wire plug J6, and the 12 V adapter (the power light on the board) |
| Motor driver FAIL | 12 V at test point TP2. The driver only answers when it has 12 V |
| Knob at rest FAIL | The 5-wire plug J5: is the knob's switch stuck, or the plug a pin off? |
| Motor, 30 deg FAIL | The motor's plug J4, and that the platter turns freely by hand |
| The camera didn't fire | The cable. The tip is the shutter, the ring is the focus and the sleeve is common to both |

## Use

| Knob | Does |
|---|---|
| Press | Starts and stops |
| Turn | Video: 0.5 to 5.0 rpm. Photo: 12, 24 or 36 stops |
| Hold | Changes between video and photo |
