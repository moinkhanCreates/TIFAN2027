# TIFAN 2027 weeder: hardware-free software (v0.2)

Deep learning pipeline: see ml/README.md. The demo uses a synthetic stand-in, NOT a weed model.

One inter-plant row. Nothing here has run on a Raspberry Pi, microcontroller, camera or field.
It drives NO motors. It is not a safety system by itself.

## Run
    pip install -r requirements.txt
    python3 -m pytest -q
    python3 -m weeder.sim
    python3 -m weeder.app --demo --save demo.mp4

## Files
| Path | Purpose |
|---|---|
| weeder/control.py | stem memory, coverage check, interlocks, retract/enter decision |
| weeder/vision.py | frame check, trained-model wrapper, pixel-to-ground map |
| weeder/sim.py | timing simulator |
| weeder/app.py | synthetic demo and camera/video replay with overlay |
| weeder/link.py | checksummed message format (serial port code not written) |
| weeder/calibrate.py | camera-to-ground calibration (needs display; untested) |
| ml/ | data conversion, split, train, safety metrics, export, Pi benchmark |
| firmware/ | C++ controller port, checked against Python on a PC only |

## What the tests show, and do not
- Logic and timing behave as expected in a simplified model; C++ matches Python on random inputs.
- They say nothing about detection accuracy on maize.
- A crop the camera NEVER sees is not protected: see "2% crops hidden" in sim_results.txt.
- Sim assumptions: constant speed, 15 fps, 80 ms latency, linear tool motion, perfect encoder.
  "Hit" = tool more than half extended within 30 mm of a stem centre.
  Per-view misses are independent random; real misses (leaves, glare) tend to repeat.
- "full-depth %" = share of run time with the tool fully in the row. It is not weeding efficiency.
- Position noise widens the protected zone because every reading is kept. Safe-leaning, but
  it costs weeding time. Change only after measuring real error.

## Known gaps
No GPIO, serial port, encoder or actuator driver, tool-position feedback, low-voltage or
overcurrent handling, multi-row coordination, or logging. app.py uses a fake constant speed.
The C++ harness does not use the link.py frames; an MCU frame parser is still needed.

## Architecture on a Pi
Pi: camera + detection. Microcontroller: encoder + RowController + tool output.
Linux on a Pi does not guarantee timing, so keep the final tool control on the microcontroller.
Four cameras with a neural network on one Pi is unproven: start with ONE row and benchmark.

## When hardware arrives
1. Benchmark the trained model on your Pi (p95 end-to-end latency, not average).
2. Calibrate; check error at marks not used for calibration.
3. Encoder on the MCU; write the serial parser; use capture-time odometer for each frame.
   The Pi must obtain that value from the MCU (timestamp sync or frame trigger).
4. LED in place of the tool, filmed at high speed, before any actuator.
5. Add tool feedback and hardware stop before powered tool tests.
