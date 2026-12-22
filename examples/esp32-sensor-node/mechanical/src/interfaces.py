"""Interfaces from design/design_spec.json. Generated: do not edit.

Change the spec and run `python -m generators.interfaces_py --spec design/design_spec.json`
(MECH-3). Lengths in mm.
"""

# the project's workflow
WORKFLOW = {'electronics_mode': 'modules', 'mechanical_process': 'fdm'}

# outer size of the closed enclosure (interfaces.enclosure_mm)
ENCLOSURE = {'x': 90.0, 'y': 60.0, 'z': 39.5}

# requirements.constraints.max_size_mm
MAX_SIZE = (90.0, 60.0, 40.0)

# modules mode: outline (x, y), holes from the module's bottom-left corner, and its placement:
# x, y from the enclosure's inside floor centre, z the module's underside, rot_deg about z
MODULES = {'bme': {'holes': [{'d': 3.0, 'x': 2.5, 'y': 5.75}],
         'name': 'GY-BME280-3.3 breakout',
         'outline': (15.0, 11.5),
         'placement': {'face': 'up',
                       'part': 'case_bottom',
                       'rot_deg': 0.0,
                       'x': 30.0,
                       'y': -18.0,
                       'z': 20.0}},
 'mcu': {'holes': [],
         'name': 'Espressif ESP32-DevKitC',
         'outline': (55.0, 28.0),
         'placement': {'face': 'up',
                       'part': 'case_bottom',
                       'rot_deg': 0.0,
                       'x': -14.5,
                       'y': 8.0,
                       'z': 22.0}},
 'oled': {'holes': [{'d': 2.0, 'x': 2.0, 'y': 2.0},
                    {'d': 2.0, 'x': 25.3, 'y': 2.0},
                    {'d': 2.0, 'x': 2.0, 'y': 25.8},
                    {'d': 2.0, 'x': 25.3, 'y': 25.8}],
          'name': 'SSD1306 0.96 in I2C OLED, 4-pin',
          'outline': (27.3, 27.8),
          'placement': {'face': 'up',
                        'part': 'case_top',
                        'rot_deg': 0.0,
                        'x': 27.5,
                        'y': 0.0,
                        'z': 31.6}}}

# custom PCB: outline, mounting holes, edge connectors (from the outline's bottom-left)
BOARD = None

# interfaces.keepouts
KEEPOUTS = []
