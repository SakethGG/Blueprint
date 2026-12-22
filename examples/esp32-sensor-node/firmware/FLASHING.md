# Flashing the firmware

1. **Driver.** The ESP32-DevKitC uses a CP210x USB-to-serial chip. On Windows, install Silicon Labs' CP210x driver; macOS and Linux have it already.
2. **PlatformIO.** `pip install platformio` (or the PlatformIO extension for VS Code).
3. **Flash.** Plug the board in by USB, then from this folder:

   ```bash
   pio run -t upload
   pio device monitor        # optional: watch the self-test at 115200 baud
   ```

   If the upload doesn't start, hold the board's **BOOT** button until it does.
4. **Self-test.** For four seconds after power-on the screen shows `SELF TEST` and a line per module. `PASSED` means both modules answered and the sensor's reading is plausible. `MISSING` names the module whose wires to check against `electronics/harness.csv`.

After the self-test the screen shows temperature, humidity and pressure, updated every 60 s.
