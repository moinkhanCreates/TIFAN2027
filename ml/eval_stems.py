"""Choose thresholds on VAL, then report once on TEST. Needs ultralytics. Not run yet.
  python3 -m ml.eval_stems --model best.pt --images dataset/images/val --labels dataset/labels/val --tol-px 20
Convert your allowed ground error in mm to pixels using the camera calibration;
public-dataset pixels do not correspond to your camera's mm."""
import argparse, pathlib
import cv2
from ultralytics import YOLO
from weeder.vision import from_result
from .metrics import evaluate

def load_truth(path, W, H):
    out = []
    for line in path.read_text().splitlines():
        v = line.split()
        cls = int(v[0])
        if int(float(v[7])):
            out.append((cls, float(v[5]) * W, float(v[6]) * H))
        else:      # no stem label: box centre
            out.append((cls, float(v[1]) * W, float(v[2]) * H))
    return out

def main():
    a = argparse.ArgumentParser()
    a.add_argument("--model", required=True); a.add_argument("--images", required=True)
    a.add_argument("--labels", required=True); a.add_argument("--tol-px", type=float, required=True)
    a.add_argument("--imgsz", type=int, default=960)
    a.add_argument("--maize-conf", type=float, nargs="+", default=[.1, .2, .3, .4, .5])
    a.add_argument("--weed-conf", type=float, default=.4)
    x = a.parse_args()
    model, data = YOLO(x.model, task="pose"), []
    for p in sorted(pathlib.Path(x.images).glob("*.jpg")):
        img = cv2.imread(str(p))
        r = model.predict(img, imgsz=x.imgsz, conf=min(x.maize_conf + [x.weed_conf]), verbose=False)[0]
        data.append((load_truth(pathlib.Path(x.labels) / f"{p.stem}.txt", img.shape[1], img.shape[0]),
                     from_result(r)))
    if not data:
        raise SystemExit("no images found")
    for c in x.maize_conf:
        print(c, evaluate(data, c, x.weed_conf, x.tol_px))

if __name__ == "__main__":
    main()
