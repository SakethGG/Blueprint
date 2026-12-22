# Presets

A preset is a fixed architecture: the output of stages 1 and 2 (requirements, architecture, interfaces) for a device Blueprint already knows how to build. Starting from one skips intake and the architect, so the pipeline begins at concept approval:

```bash
python -m orchestrator init projects/my-node --preset esp32-sensor-node
```

`init` copies the preset's `idea.md` and `design_spec.json`, then checks stages 1 and 2 with their gates. Nothing is trusted: if the preset's spec doesn't pass, the stage stays open.

| Preset | Workflow | What it is |
|---|---|---|
| [`esp32-sensor-node`](esp32-sensor-node/) | FDM + modules | ESP32-DevKitC, BME280 and a 0.96 in OLED over I2C, in a two-part printed case. The completed build is [`examples/esp32-sensor-node`](../examples/esp32-sensor-node/) |

A preset's workflow can still be changed after `init` with `python -m orchestrator set-workflow`; stage 2 then runs again.
