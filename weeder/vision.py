"""Detectors return [(u, v, conf)] stem pixels. detect() also reports frame validity."""
import cv2
import numpy as np

def frame_ok(img, min_mean=35, max_mean=225, min_sharp=15.0):
    """Rejects dark, washed-out, or featureless/covered frames. Tune on real images.
    It cannot catch every bad image (e.g. partial mud on the lens)."""
    if img is None or img.size == 0:
        return False
    g = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    return bool(min_mean <= g.mean() <= max_mean
                and cv2.Laplacian(g, cv2.CV_64F).var() >= min_sharp)

def from_result(r):
    """Ultralytics pose result -> [(cls, x, y, conf)] stem points. cls 0 maize, 1 weed.
    Falls back to box centre when the keypoint is unsure."""
    if r.boxes is None or len(r.boxes) == 0:
        return []
    if r.keypoints is None or r.keypoints.conf is None:
        raise ValueError("need a pose model with keypoint confidence")
    arr = lambda t: np.asarray(t.cpu() if hasattr(t, "cpu") else t)
    cls, conf, box = arr(r.boxes.cls), arr(r.boxes.conf), arr(r.boxes.xywh)
    kp, kc = arr(r.keypoints.xy), arr(r.keypoints.conf)
    out = []
    for i in range(len(cls)):
        x, y = kp[i, 0] if kc[i, 0] >= 0.5 else box[i, :2]
        out.append((int(cls[i]), float(x), float(y), float(conf[i])))
    return out

class YoloDetector:
    """Trained maize/weed pose model: .pt, .onnx, or an Ultralytics Hailo export folder.
    detect() returns MAIZE stems for crop protection; weed stems are kept in .weeds.
    Not run during development (ultralytics and weights unavailable)."""
    def __init__(self, path, imgsz=640, maize_conf=0.25, weed_conf=0.4):
        from ultralytics import YOLO
        self.model = YOLO(path, task="pose")
        names = self.model.names
        if names is not None and (names.get(0), names.get(1)) != ("maize", "weed"):
            raise ValueError(f"model classes must be 0=maize, 1=weed; got {names}")
        self.imgsz, self.mc, self.wc, self.weeds = imgsz, maize_conf, weed_conf, []

    def detect(self, img):
        r = self.model.predict(img, imgsz=self.imgsz, conf=min(self.mc, self.wc), verbose=False)[0]
        pts = from_result(r)
        self.weeds = [(x, y, c) for k, x, y, c in pts if k == 1 and c >= self.wc]
        return [(x, y, c) for k, x, y, c in pts if k == 0 and c >= self.mc]

class GroundMap:
    """Pixel -> ground mm. Ground coords: (lateral, distance ahead of tool)."""
    def __init__(self, pixel_pts, ground_pts):
        if len(pixel_pts) < 4:
            raise ValueError("need at least 4 point pairs")
        self.H, _ = cv2.findHomography(np.float32(pixel_pts), np.float32(ground_pts))
        if self.H is None:
            raise ValueError("bad calibration points")

    def __call__(self, u, v):
        p = cv2.perspectiveTransform(np.float32([[[u, v]]]), self.H)[0][0]
        return float(p[0]), float(p[1])
