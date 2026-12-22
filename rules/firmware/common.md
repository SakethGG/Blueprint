# Firmware rules

Applies to stage 4c (Firmware) in every workflow, and to the flashing and self-test steps of the assembly guide (stage 8).

## Design thinking

The builder flashes the firmware once and expects the device to work. Keep it one small PlatformIO project that builds the same way on any computer, uses the pins the spec fixed, and tells the builder at power-on whether the hardware is wired right. A clear self-test is worth more than features.

## Rules

- **FW-1. Pins come from the spec.** The firmware uses the `PIN_<SIGNAL>` defines in `firmware/include/pins.h`, generated from `interfaces.pin_map` with `python -m generators.pins_h`. Never type a pin number in the code, and never edit `pins.h` by hand.
- **FW-2. One PlatformIO project.** `firmware/platformio.ini` with one environment for the target board (`spec.firmware.env`), the platform and every library pinned to a major version, so a later build gets the same code.
- **FW-3. Zero errors, zero warnings.** The project's own code (`src/`, `include/`) compiles with no warnings. Warnings inside libraries are logged, not failed: report them upstream, don't patch libraries.
- **FW-4. Self-test at power-on.** For the first seconds after boot, check every module the spec lists (an I2C scan finds each address, a sensor returns a plausible reading) and show the result where the builder can see it: on the display if there is one, and always on the serial port. The assembly guide's last step is this self-test.
- **FW-5. Nothing secret in the code.** Wi-Fi passwords and API keys go in a file the builder writes (`include/secrets.h`, listed in `.gitignore`), with a `secrets.example.h` beside it.
- **FW-6. Flashing in one command.** `FLASHING.md` gives the driver to install (CP210x or CH340 for most dev boards), then `pio run -t upload`, and what the self-test shows when it passes.

## Gates (stage 4c)

| Check | Tool | Pass when |
|---|---|---|
| Pins current | `gates/firmware_pins.py` | `firmware/include/pins.h` matches the spec (FW-1) |
| Build | `gates/firmware_build.py` runs `pio run` | Exit code 0 and no warning in the project's own files (FW-3) |
| Simulation (optional) | Wokwi | The self-test passes where Wokwi supports the board |

## Your rules

<!-- Add your own firmware rules here, e.g.
- **FW-U1.** Use ESP-IDF instead of Arduino.
-->
