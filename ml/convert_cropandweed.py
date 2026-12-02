"""CropAndWeed boxes+stems -> YOLO pose labels. Classes: 0 maize, 1 weed.
CSV columns (per the dataset repo): Left,Top,Right,Bottom,LabelID,StemX,StemY
Default IDs are the Fine24 table in the paper supplement: 1=Maize, 9..24=weeds.
CHECK that your --bboxes folder uses those IDs, then inspect labels by eye.

Every other ID (other crops, generic vegetation) is greyed out so it is not learned as
background. If such a box overlaps a maize/weed box, the whole image is skipped.

Output: out/<session>/<name>.jpg + .txt, the input layout of ml/split.py.
--session-regex must capture the recording session from the file name (group 1)."""
import argparse, collections, csv, pathlib, re
import cv2

def parse_rows(path):
    rows = []
    with open(path, newline="") as f:
        for n, r in enumerate(csv.reader(f)):
            if not r:
                continue
            try:
                l, t, rt, b, cid, sx, sy = (float(x) for x in r[:7])
            except ValueError:
                if n == 0:       # header
                    continue
                raise ValueError(f"{path}: bad row {n + 1}: {r}")
            rows.append((l, t, rt, b, int(cid), sx, sy))
    return rows

def overlap(a, b):
    return a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]

def convert(rows, W, H, maize_ids, weed_ids):
    """Returns (label_lines, boxes_to_grey) or None if the image must be skipped."""
    keep, grey = [], []
    for r in rows:
        cls = 0 if r[4] in maize_ids else 1 if r[4] in weed_ids else None
        (grey if cls is None else keep).append((r, cls))
    if any(overlap(g[0], k[0]) for g in grey for k in keep):
        return None
    lines = []
    for (l, t, rt, b, _, sx, sy), cls in keep:
        l, rt = max(0, l), min(W, rt)
        t, b = max(0, t), min(H, b)
        if rt - l < 2 or b - t < 2:
            return None
        vis = 2 if 0 <= sx < W and 0 <= sy < H else 0
        kx, ky = (sx / W, sy / H) if vis else (0, 0)
        lines.append(f"{cls} {(l+rt)/2/W:.6f} {(t+b)/2/H:.6f} {(rt-l)/W:.6f} {(b-t)/H:.6f} "
                     f"{kx:.6f} {ky:.6f} {vis}")
    return lines, [g[0][:4] for g in grey]

def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("--images", required=True); a.add_argument("--bboxes", required=True)
    a.add_argument("--out", required=True); a.add_argument("--session-regex", required=True)
    a.add_argument("--maize-ids", type=int, nargs="+", default=[1])
    a.add_argument("--weed-ids", type=int, nargs="+", default=list(range(9, 25)))
    a.add_argument("--maize-images-only", action="store_true")
    x = a.parse_args()
    out, rx, stats = pathlib.Path(x.out), re.compile(x.session_regex), collections.Counter()
    for c in sorted(pathlib.Path(x.bboxes).glob("*.csv")):
        img = cv2.imread(str(pathlib.Path(x.images) / f"{c.stem}.jpg"))
        m = rx.search(c.stem)
        if img is None or not m:
            stats["missing image or session"] += 1; continue
        rows = parse_rows(c)
        if x.maize_images_only and not any(r[4] in x.maize_ids for r in rows):
            stats["no maize"] += 1; continue
        res = convert(rows, img.shape[1], img.shape[0], set(x.maize_ids), set(x.weed_ids))
        if res is None:
            stats["skipped overlap/bad box"] += 1; continue
        lines, grey = res
        for l, t, r, b in grey:
            cv2.rectangle(img, (int(l), int(t)), (int(r), int(b)), (114, 114, 114), -1)
        d = out / m.group(1); d.mkdir(parents=True, exist_ok=True)
        cv2.imwrite(str(d / f"{c.stem}.jpg"), img, [cv2.IMWRITE_JPEG_QUALITY, 95])
        (d / f"{c.stem}.txt").write_text("".join(s + "\n" for s in lines))
        stats["written"] += 1
        for s in lines:
            stats["maize boxes" if s[0] == "0" else "weed boxes"] += 1
    print(dict(stats))
    if not stats["maize boxes"]:
        raise SystemExit("no maize boxes: check --maize-ids and paths")

if __name__ == "__main__":
    main()
