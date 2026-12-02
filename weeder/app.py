"""Live/recorded pipeline with PoC overlay. SIMULATED tool output: drives no hardware.
  python3 -m weeder.app --demo --save demo.mp4
  python3 -m weeder.app --source 0 --calib calib.yaml --odo-kmh 2.0 --show
"""
import argparse, random, time
import cv2, numpy as np, yaml
from .config import load
from .control import RowController
from .vision import YoloDetector, GroundMap, frame_ok
from .synthetic import SyntheticStub

W, H = 640, 480

def demo_map(cfg):
    # image top = far from tool, bottom = near
    return GroundMap([(0, 0), (W, 0), (W, H), (0, H)],
                     [(-200, cfg.cam_far_mm), (200, cfg.cam_far_mm),
                      (200, cfg.cam_near_mm), (-200, cfg.cam_near_mm)])

def render(cfg, odo, crops, weeds):
    rng = np.random.default_rng(1)
    img = np.clip(rng.normal((60, 90, 120), 18, (H, W, 3)), 0, 255).astype(np.uint8)
    for items, rad in ((crops, 30), (weeds, 9)):
        for s, lat in items:
            ahead = s - odo
            if cfg.cam_near_mm <= ahead <= cfg.cam_far_mm:
                u = int((lat + 200) / 400 * W)
                v = int((cfg.cam_far_mm - ahead) / (cfg.cam_far_mm - cfg.cam_near_mm) * H)
                cv2.circle(img, (u, v), rad, (40, 190, 50), -1)
    return img

def overlay(img, dets, ctl, ok, odo, kmh, cmd, label):
    out = img.copy()
    for u, v, c in dets:
        cv2.drawMarker(out, (int(u), int(v)), (0, 0, 255), cv2.MARKER_CROSS, 30, 3)
        cv2.putText(out, f"crop {c:.2f}", (int(u) + 15, int(v)), 0, .6, (0, 0, 255), 2)
    cv2.rectangle(out, (0, 0), (W, 95), (0, 0, 0), -1)
    for i, t in enumerate([f"{label}", f"{kmh:.1f} km/h  odo {odo/1000:.2f} m  frame {'OK' if ok else 'BAD'}",
                           f"{ctl.state.name}: {ctl.reason}   tool cmd: {'IN ROW' if cmd else 'RETRACTED'}"]):
        cv2.putText(out, t, (8, 25 + 28 * i), 0, .6, (255, 255, 255), 1)
    return out

def main():
    a = argparse.ArgumentParser()
    a.add_argument("--config", default="config.yaml")
    a.add_argument("--demo", action="store_true", help="synthetic scene")
    a.add_argument("--source", help="camera index or video file")
    a.add_argument("--calib", help="yaml with pixel_pts and ground_pts")
    a.add_argument("--model", help="trained maize/weed pose model (required for real images)")
    a.add_argument("--imgsz", type=int, default=640)
    a.add_argument("--odo-kmh", type=float, default=1.5, help="FAKE speed until an encoder exists")
    a.add_argument("--save"); a.add_argument("--show", action="store_true")
    a.add_argument("--seconds", type=float, default=12)
    x = a.parse_args()
    cfg = load(x.config)
    if not x.demo and (x.source is None or not x.calib or not x.model):
        a.error("use --demo, or give --source, --calib and --model")
    det = SyntheticStub() if x.demo else YoloDetector(x.model, x.imgsz, maize_conf=cfg.min_conf)
    if x.demo:
        gm, cap, fps = demo_map(cfg), None, 15.0
        rng, s, crops = random.Random(2), 600.0, []
        while s < 20000:
            crops.append((s, rng.uniform(-15, 15))); s += rng.uniform(203, 254)
        weeds = [(rng.uniform(300, 20000), rng.choice([-1, 1]) * rng.uniform(70, 170)) for _ in range(150)]
    else:
        with open(x.calib) as f:
            c = yaml.safe_load(f)
        gm = GroundMap(c["pixel_pts"], c["ground_pts"])
        live = x.source.isdigit()
        cap = cv2.VideoCapture(int(x.source) if live else x.source)
        if not cap.isOpened():
            raise SystemExit(f"cannot open {x.source}")
        fps = cap.get(cv2.CAP_PROP_FPS) or 15.0
    ctl, writer, times = RowController(cfg), None, []
    v = x.odo_kmh / 3.6 * 1000
    start, n = time.monotonic(), 0
    while True:
        # recorded/demo use video time; a live camera uses the wall clock
        t = time.monotonic() - start if cap is not None and live else n / fps
        if t >= x.seconds:
            break
        odo = v * t
        if cap is None:
            img = render(cfg, odo, crops, weeds)
        else:
            got, img = cap.read()
            if not got:
                break
        t0 = time.perf_counter()
        ok = frame_ok(img)
        dets = det.detect(img) if ok else []
        times.append((time.perf_counter() - t0) * 1000)
        ms = t * 1000
        ctl.heartbeat(ms)
        ctl.vision(ms, odo, [(gm(u, w)[1], c) for u, w, c in dets], ok)
        # replay does not model processing latency; use weeder.sim for timing
        cmd = ctl.update(ms, odo, v, True, True)
        for u, w, _ in getattr(det, "weeds", []) if ok else []:
            cv2.drawMarker(img, (int(u), int(w)), (0, 255, 255), cv2.MARKER_TILTED_CROSS, 20, 2)
        out = overlay(img, dets, ctl, ok, odo, x.odo_kmh, cmd,
                      "SIMULATION: synthetic scene" if x.demo else "REPLAY: fake odometer, no hardware")
        if x.save:
            if writer is None:
                writer = cv2.VideoWriter(x.save, cv2.VideoWriter_fourcc(*"mp4v"), fps, (out.shape[1], out.shape[0]))
                if not writer.isOpened():
                    raise SystemExit("cannot write video")
            writer.write(out)
            if n == int(fps * 4):
                cv2.imwrite("demo_frame.png", out)
        if x.show:
            cv2.imshow("weeder", out)
            if cv2.waitKey(1) == 27:
                break
        n += 1
    if writer:
        writer.release()
    if times:
        print(f"{n} frames; detect p95 {np.percentile(times, 95):.1f} ms on THIS computer (not a Pi)")

if __name__ == "__main__":
    main()
