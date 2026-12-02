"""Export a trained YOLO11 pose model. NOT run during development.
hailo: needs Linux x86_64 + Hailo Dataflow Compiler; calibrate INT8 with YOUR images.
Re-run eval_stems on the exported model: quantisation can change results."""
import argparse
from ultralytics import YOLO
a = argparse.ArgumentParser()
a.add_argument("model"); a.add_argument("--format", choices=["onnx", "hailo"], required=True)
a.add_argument("--imgsz", type=int, default=640); a.add_argument("--data", help="calibration yaml")
a.add_argument("--target", default="hailo8")
x = a.parse_args()
kw = dict(format=x.format, imgsz=x.imgsz)
if x.format == "hailo":
    if not x.data:
        a.error("--data is required for hailo calibration")
    kw.update(name=x.target, data=x.data)
print(YOLO(x.model).export(**kw))
