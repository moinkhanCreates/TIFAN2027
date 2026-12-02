"""GPU training (laptop with NVIDIA GPU, or Colab). NOT run during development.
  pretrain: python3 -m ml.train --data public.yaml --model yolo11s-pose.pt --name s_public
  finetune: python3 -m ml.train --data own.yaml --model runs/pose/s_public/weights/best.pt \
              --name s_own --finetune
Hyperparameters are starting points, not tuned results."""
import argparse
from ultralytics import YOLO

def main():
    a = argparse.ArgumentParser()
    a.add_argument("--data", required=True); a.add_argument("--model", default="yolo11s-pose.pt")
    a.add_argument("--name", required=True); a.add_argument("--imgsz", type=int, default=960)
    a.add_argument("--batch", type=int, default=8); a.add_argument("--finetune", action="store_true")
    x = a.parse_args()
    kw = dict(data=x.data, imgsz=x.imgsz, batch=x.batch, name=x.name, seed=0,
              epochs=200, patience=40, cos_lr=True, close_mosaic=15,
              hsv_h=.015, hsv_s=.6, hsv_v=.5, degrees=180, scale=.4, translate=.1,
              fliplr=.5, flipud=.5, mosaic=1.0)
    if x.finetune:
        kw.update(optimizer="AdamW", lr0=3e-4, epochs=100, patience=25, mosaic=.5)
    YOLO(x.model).train(**kw)

if __name__ == "__main__":
    main()
