"""Stand-in for the SYNTHETIC demo only (flat discs). It is not a weed detector and
app.py never uses it on camera or video input."""
import cv2
import numpy as np

class SyntheticStub:
    def __init__(self, min_area=1500, thresh=40):
        self.min_area, self.thresh = min_area, thresh

    def detect(self, img):
        b, g, r = [x.astype(np.int16) for x in cv2.split(img)]
        mask = (((2 * g - r - b) > self.thresh) * 255).astype(np.uint8)
        mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
        n, _, stats, cent = cv2.connectedComponentsWithStats(mask)
        return [(float(cent[i][0]), float(cent[i][1]), 1.0)
                for i in range(1, n) if stats[i, cv2.CC_STAT_AREA] >= self.min_area]
