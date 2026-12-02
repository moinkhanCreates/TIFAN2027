"""Run ON THE PI with recorded images. Times preprocessing+inference+decoding only
(not camera capture or the serial link). Not run yet.
  python3 -m ml.benchmark --model best_hailo_model --images folder"""
import argparse, pathlib, time
import cv2, numpy as np
from weeder.vision import YoloDetector
a = argparse.ArgumentParser()
a.add_argument("--model", required=True); a.add_argument("--images", required=True)
a.add_argument("--imgsz", type=int, default=640); a.add_argument("--n", type=int, default=500)
x = a.parse_args()
imgs = [cv2.imread(str(p)) for p in sorted(pathlib.Path(x.images).glob("*.jpg"))[:50]]
if not imgs:
    raise SystemExit("no images")
det = YoloDetector(x.model, x.imgsz)
for im in imgs[:5]:
    det.detect(im)
t = []
for i in range(x.n):
    t0 = time.perf_counter(); det.detect(imgs[i % len(imgs)]); t.append((time.perf_counter() - t0) * 1000)
print({f"p{q}_ms": round(float(np.percentile(t, q)), 1) for q in (50, 95, 99)}, "max", round(max(t), 1))
