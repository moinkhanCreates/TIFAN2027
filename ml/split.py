"""Split by SESSION to avoid near-identical frames in train and test.
  raw/<session>/<name>.jpg + <name>.txt (YOLO pose label)
  python3 ml/split.py raw dataset"""
import pathlib, random, shutil, sys
src, dst = map(pathlib.Path, sys.argv[1:3])
if dst.exists():
    raise SystemExit(f"{dst} already exists; choose a new folder")
ses = sorted(p for p in src.iterdir() if p.is_dir())
if len(ses) < 3:
    raise SystemExit("need at least 3 recording sessions")
random.Random(0).shuffle(ses)
k = max(1, round(len(ses) * .15))
groups = {"val": ses[:k], "test": ses[k:2 * k], "train": ses[2 * k:]}
for split, folders in groups.items():
    for kind in ("images", "labels"):
        (dst / kind / split).mkdir(parents=True)
    for d in folders:
        for img in d.glob("*.jpg"):
            lab = img.with_suffix(".txt")
            if not lab.exists():   # empty .txt = reviewed, no crop. Missing = unlabelled
                print("skipped unlabelled:", img); continue
            name = f"{d.name}_{img.stem}"
            shutil.copy(img, dst / "images" / split / f"{name}.jpg")
            shutil.copy(lab, dst / "labels" / split / f"{name}.txt")
    print(split, [d.name for d in folders])
