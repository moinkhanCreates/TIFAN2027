"""Click 4+ marks in a camera image, type each ground position, writes calib.yaml.
  python3 -m weeder.calibrate photo.jpg      (needs a display)"""
import sys
import cv2, yaml
from .vision import GroundMap

def main():
    img = cv2.imread(sys.argv[1])
    if img is None:
        raise SystemExit("cannot read image")
    pts = []
    def click(ev, u, v, *_):
        if ev == cv2.EVENT_LBUTTONDOWN:
            pts.append([u, v]); cv2.circle(img, (u, v), 5, (0, 0, 255), -1)
    cv2.namedWindow("calib"); cv2.setMouseCallback("calib", click)
    print("Click marks, then press Enter.")
    while True:
        cv2.imshow("calib", img)
        if cv2.waitKey(20) == 13:
            break
    cv2.destroyAllWindows()
    ground = [[float(a) for a in input(f"point {i+1} {p}: lateral_mm,ahead_of_tool_mm = ").split(",")]
              for i, p in enumerate(pts)]
    GroundMap(pts, ground)
    with open("calib.yaml", "w") as f:
        yaml.safe_dump({"pixel_pts": pts, "ground_pts": ground}, f)
    print("saved calib.yaml (check it with extra marks not used here)")

if __name__ == "__main__":
    main()
