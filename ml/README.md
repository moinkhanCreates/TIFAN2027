# Maize / weed deep learning pipeline

STATUS: no model is trained. No accuracy or speed is known. Training, export, evaluation
on a model and Pi inference have NOT been run. Converter and metric logic have unit tests.

## Model
- YOLO11 pose, classes maize + weed, one keypoint per plant (stem base).
- Compare yolo11s-pose and yolo11m-pose; also nano if latency requires. Pick on your TEST
  protocol: first maize stem safety, then weed recall, then latency on the Pi.
- Train at 960; Hailo export defaults here to 640. Evaluate the FINAL exported size:
  small weeds can vanish when downscaled.
- YOLO11 chosen because Ultralytics' Hailo export lists YOLO11 pose, not YOLO26 pose.
  https://docs.ultralytics.com/integrations/hailo
- Proposed hardware: Pi 5 + 26 TOPS Hailo-8 AI HAT+ (one camera first).

## Data
1. CropAndWeed (https://github.com/cropandweed/cropandweed-dataset): boxes, masks, stems.
   Supplement lists 6,018 maize instances in 1,834 images. NON-COMMERCIAL licence; read it.
   European weed classes and imagery: do not assume it transfers to your field.
2. Your own images (needed): final camera, height, hood, lights. Several dates/fields,
   growth stages up to 380 mm, wet/dry soil, shade/sun, motion blur, dense and
   maize-touching weeds, local weed species, images with no maize.
   Label EVERY plant (maize or weed) with box + stem. Hidden stem: set visibility 0.
   Have a second person check labels; include farmer/agronomist help for weed ID.
3. Cotton is not covered. TIFAN weed surrogates may need their own images.

## Steps
    python3 -m ml.convert_cropandweed --images I --bboxes B --out raw_public --session-regex 'REGEX'
    python3 ml/split.py raw_public dataset_public
    python3 -m ml.train --data ml/data_public.yaml --model yolo11s-pose.pt --name s_public
    python3 ml/split.py raw_own dataset_own
    python3 -m ml.train --data ml/data_own.yaml --model <public best.pt> --name s_own --finetune
    python3 -m ml.eval_stems ... (val: choose threshold; test: report once)
    python3 -m ml.export best.pt --format hailo --data ml/data_own.yaml
    python3 -m ml.benchmark --model <export folder> --images <folder>   # on the Pi
Look at the file names before writing REGEX. Draw 50 converted labels and inspect them
(no drawing tool is included). Keep test sessions fixed and out of calibration data.

## Acceptance gates: set numbers BEFORE seeing test results
maize missed (count, not just %), 95th and max stem error in mm on your camera, weed
predictions on maize, weed recall by growth stage, Pi p99 latency, and results on a
field/date never used in training.

## Safety behaviour
The tool controller uses maize only to decide where to retract. Weed detections are for
display/measurement now. A maize plant the model misses can still be hit.

## Licences
Check CropAndWeed (non-commercial) and Ultralytics (AGPL-3.0 or paid licence) with your
faculty advisor, especially because TIFAN includes a commercial pitch.
