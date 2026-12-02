# TIFAN 2027 Weeder : Hardware-Free Software (v0.2)

<div align="center">

![Status](https://img.shields.io/badge/Status-Software--Only_v0.2-007EC6?style=flat-square)
![Stack](https://img.shields.io/badge/Stack-Python_%7C_C%2B%2B_%7C_ONNX-E05D44?style=flat-square)
![Scope](https://img.shields.io/badge/Scope-Single--Row_Inter--Plant_Weeder-DF8300?style=flat-square)
<br>
![Target](https://img.shields.io/badge/Target-TIFAN_2027_%C2%B7_Maize-4C5B6E?style=flat-square)
![Validation](https://img.shields.io/badge/Validation-Sim_%26_C%2B%2B_Parity_Only-10B981?style=flat-square)

</div>

> [!WARNING]
> **Hardware-Free Prototype Scope:** Covers **one inter-plant row** only. Nothing here has run on a Raspberry Pi, microcontroller, camera, or field. It **drives NO motors** and is **not a safety system by itself**.
> For the deep learning pipeline, see [`ml/README.md`](ml/README.md) — the included demo uses a **synthetic stand-in, NOT a trained weed model**.

---

## Visual Demo Preview

The synthetic replay runner (`weeder.app --demo`) overlays controller state, simulated ground speed, odometer position, frame validity, and detected crop keep-out targets onto each frame:

<div align="center">
  <img src="demo_frame.png" alt="Synthetic Demo Frame Overlay" width="600" />
  <br>
  <sub><b>Figure 1:</b> Frame from <a href="demo.mp4"><code>demo.mp4</code></a> showing <code>WORKING</code> state, crop detection overlay, and retracted tool command (<code>1.5 km/h</code>, <code>1.67 m</code> odometer).</sub>
</div>

---

## System Architecture (Target Pi + MCU Split)

Linux on a Raspberry Pi does not guarantee real-time timing, so vision inference stays on the Pi while deterministic timing, encoder tracking, and final tool actuation live on a dedicated microcontroller (MCU). Four cameras with a neural network on one Pi is unproven — start with **one row** and benchmark first.

```mermaid
flowchart LR
    subgraph PI["Raspberry Pi 5 + Hailo-8 AI HAT+ (Not Run on Hardware)"]
        CAM["Row Camera (250-550 mm ahead)"] --> VIS["weeder/vision.py: Frame Check and Pixel-to-Ground Map"]
        VIS --> LINK_TX["weeder/link.py: Checksummed Msg Format"]
    end

    subgraph LINK["Serial Link (Driver Not Written)"]
        LINK_TX -. "Stems ahead_mm + odo_at_capture" .-> PARSER["MCU Frame Parser (Needed)"]
        ENC -. "Capture-time odometer sync" .-> VIS
    end

    subgraph MCU["Microcontroller (Real-Time Tool Control)"]
        ENC["Wheel Encoder (Driver Needed)"] --> CTRL["RowController (control.py / row_controller.h)"]
        PARSER --> CTRL
        INTERLOCK["Hitch, Arm, E-Stop and Heartbeat"] --> CTRL
        CTRL --> ACT["Tool Output (No GPIO / Actuator Driver Yet)"]
    end
```

---

## Controller State & Safety Interlocks

`RowController` defaults to **RETRACTED** (`extend = False`) and only enters the row when the ground ahead is continuously observed, clear of protected crop zones (`guard_mm + margin_mm`), and all interlocks pass:

```mermaid
stateDiagram-v2
    [*] --> STANDBY : start
    STANDBY --> WORKING : armed and hitch_down and heartbeat OK and v in range
    WORKING --> STANDBY : disarmed / hitch raised / reverse / speed out of range
    WORKING --> WORKING : vision stale / ground not seen / crop (RETRACTED)
    WORKING --> WORKING : clear and covered (EXTEND TOOL)
    STANDBY --> FAULT : estop / encoder fail / heartbeat lost
    WORKING --> FAULT : estop / encoder fail / heartbeat lost
    FAULT --> STANDBY : reset_fault()
```

---

## Quick Start

```bash
pip install -r requirements.txt
python3 -m pytest -q
python3 -m weeder.sim
python3 -m weeder.app --demo --save demo.mp4
```

---

## Repository Files

| Path | Purpose |
| :--- | :--- |
| [`weeder/control.py`](weeder/control.py) | Stem memory (`StemMap`), coverage check, interlocks, retract/enter decision |
| [`weeder/vision.py`](weeder/vision.py) | Frame check, trained-model wrapper, pixel-to-ground map |
| [`weeder/sim.py`](weeder/sim.py) | Timing simulator |
| [`weeder/app.py`](weeder/app.py) | Synthetic demo and camera/video replay with overlay |
| [`weeder/link.py`](weeder/link.py) | Checksummed message format (serial port code not written) |
| [`weeder/calibrate.py`](weeder/calibrate.py) | Camera-to-ground calibration (needs display; untested) |
| [`config.yaml`](config.yaml) | Assumed physical, timing, and camera geometry parameters |
| [`ml/`](ml/README.md) | Data conversion, split, train, safety metrics, export, Pi benchmark |
| [`firmware/`](firmware/row_controller.h) | C++ controller port, checked against Python on a PC only |

---

## Simulation Results & Test Boundaries

Key scenarios from [`sim_results.txt`](sim_results.txt) (1,060 simulated crops per run; default `guard 50 mm`, `70 ms` stroke):

| Scenario | Speed (km/h) | Crops | Hits | Full-Depth % |
| :--- | :---: | :---: | :---: | :---: |
| Ideal vision | 1.5 | 1,060 | 0 | 18.1% |
| 10 mm position noise | 1.5 | 1,060 | 0 | 5.8% |
| 20% frames dropped | 1.5 | 1,060 | 0 | 16.8% |
| 2% crops hidden | 1.5 | 1,060 | 23 | 19.8% |
| Ideal vision | 2.0 | 1,060 | 0 | 9.7% |
| Ideal vision | 2.5 | 1,060 | 0 | 3.5% |

### What the tests show, and do not
- Logic and timing behave as expected in a simplified model; C++ matches Python on random inputs.
- They say **nothing** about detection accuracy on maize.
- A crop the camera **never** sees is not protected: see `"2% crops hidden"` in [`sim_results.txt`](sim_results.txt).
- **Sim assumptions:** constant speed, `15 fps`, `80 ms` latency, linear tool motion, perfect encoder. `"Hit"` = tool more than half extended within `30 mm` of a stem centre. Per-view misses are independent random; real misses (leaves, glare) tend to repeat.
- `"full-depth %"` = share of run time with the tool fully in the row. It is **not** weeding efficiency.
- Position noise widens the protected zone because every reading is kept. Safe-leaning, but it costs weeding time. Change only after measuring real error.

---

## Known Gaps

- No GPIO, serial port, encoder or actuator driver, tool-position feedback, low-voltage or overcurrent handling, multi-row coordination, or logging.
- [`weeder/app.py`](weeder/app.py) uses a fake constant speed.
- The C++ harness ([`firmware/host_harness.cpp`](firmware/host_harness.cpp)) does not use [`weeder/link.py`](weeder/link.py) frames; an MCU frame parser is still needed.

---

## When Hardware Arrives

> [!IMPORTANT]
> Complete hardware validation strictly in sequence before enabling powered actuators:

1. **Benchmark** the trained model on your Pi (`p95` end-to-end latency, not average).
2. **Calibrate** camera-to-ground geometry; check error at marks not used for calibration.
3. **Wire encoder & serial sync:** Encoder on the MCU; write the serial parser; use capture-time odometer for each frame. The Pi must obtain that value from the MCU (timestamp sync or frame trigger).
4. **LED dry run:** Put an LED in place of the tool, filmed at high speed, before any actuator.
5. **Hardware safety:** Add tool feedback and a hardware stop before powered tool tests.
