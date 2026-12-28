# Credits and third-party licences

Blueprint is under the [MIT licence](LICENSE). A few files in this repository come from other projects, or are based on their work. Those parts keep their own licences, listed here.

## Design rules based on text-to-cad

The default rules in [`rules/mechanical/`](rules/mechanical/) are condensed from the manufacturing references of [text-to-cad](https://github.com/earthtojake/text-to-cad). [`rules/README.md`](rules/README.md#where-the-defaults-come-from) says which rules are Blueprint's own. text-to-cad's licence:

```
MIT License

Copyright (c) 2026 Thompson Labs Inc.

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```

## Circuit-board footprints from KiCad

Three footprints in [`examples/photo-turntable/pcb/kicad/turntable.pretty/`](examples/photo-turntable/pcb/kicad/turntable.pretty/) are changed copies from the [KiCad libraries](https://gitlab.com/kicad/libraries/kicad-footprints), made by the KiCad community:

| Footprint | What was changed |
|---|---|
| `ESP32-S3-WROOM-1_AntennaAtEdge` | The area kept clear for the antenna, the courtyard, the layers of its keepout, and the size of the via holes |
| `USB_C_Receptacle_GCT_USB4105-xx-A_16P_TopMnt_Horizontal_PegClearance` | Four ground pads are 0.1 mm shorter |
| `VQFN-28-1EP_5x5mm_P0.5mm_EP3.7x3.7mm_ThermalVias` | The size of the vias, how its pads join the copper areas, and its 3D model |

These three files stay under the KiCad libraries' licence, [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) with [KiCad's exception for designs](https://www.kicad.org/libraries/license/). The exception lets you use them in a board, and the board can have any licence. The fourth footprint, for the camera socket, is Blueprint's own.

The turntable's schematic, board and `board.step` also use symbols, footprints and 3D models from the KiCad libraries, under the same exception.

## Fonts

The website and three of the README's pictures (`docs/images/gates.svg`, `hero.svg` and `workflows.svg`) include parts of these fonts. All three are under the SIL Open Font License 1.1:

- **Inter**, © 2016 The Inter Project Authors: [licence](site/fonts/inter-LICENSE.txt)
- **Space Grotesk**, © 2020 The Space Grotesk Project Authors: [licence](site/fonts/space-grotesk-LICENSE.txt)
- **IBM Plex Mono**, © 2017 IBM Corp.: [licence](site/fonts/mono-LICENSE.txt)

## Used, but not included

These are downloaded when you need them, each under its own licence:

- [text-to-cad](https://github.com/earthtojake/text-to-cad) (MIT, © 2026 Thompson Labs Inc.) and [KiCAD-MCP-Server](https://github.com/mixelpixx/KiCAD-MCP-Server) (MIT, © 2024 mixelpixx), by [`scripts/setup_thirdparty.sh`](scripts/setup_thirdparty.sh)
- The firmware libraries named in each example's `firmware/platformio.ini`, by PlatformIO
