"""Interfaces from design/design_spec.json. Generated: do not edit.

Change the spec and run `python -m generators.interfaces_py --spec design/design_spec.json`
(MECH-3). Lengths in mm.
"""

# the project's workflow
WORKFLOW = {'electronics_mode': 'custom_pcb', 'mechanical_process': 'fdm'}

# outer size of the closed enclosure (interfaces.enclosure_mm)
ENCLOSURE = {'x': 200.0, 'y': 200.0, 'z': 87.5}

# requirements.constraints.max_size_mm
MAX_SIZE = (220.0, 220.0, 110.0)

# modules mode: outline (x, y), holes from the module's bottom-left corner, and its placement:
# x, y of the module's centre from the enclosure's centre, z its underside above the
# enclosure's outer bottom, rot_deg about z
MODULES = {}

# custom PCB: outline, mounting holes, edge connectors (from the outline's bottom-left)
BOARD = {'connectors': [{'edge': 'top', 'pos_mm': 16.0, 'ref': 'J1', 'type': 'DC jack 5.5 x 2.1 mm'},
                {'edge': 'top', 'pos_mm': 36.0, 'ref': 'J2', 'type': 'USB-C'},
                {'edge': 'top',
                 'pos_mm': 54.0,
                 'ref': 'J3',
                 'type': '3.5 mm camera remote socket'}],
 'h': 50.0,
 'holes': [{'d': 3.2, 'x': 3.5, 'y': 3.5},
           {'d': 3.2, 'x': 86.5, 'y': 3.5},
           {'d': 3.2, 'x': 3.5, 'y': 46.5},
           {'d': 3.2, 'x': 86.5, 'y': 46.5}],
 'thickness': 1.6,
 'w': 90.0}

# interfaces.keepouts
KEEPOUTS = [{'h': 26,
  'name': 'antenna',
  'w': 7,
  'why': "No copper, parts or screws by the ESP32's antenna",
  'x': 83,
  'y': 12}]
