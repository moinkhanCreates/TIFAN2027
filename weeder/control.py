"""Tool decision logic for ONE row. Positions are odometer mm: a stem at S is
level with the tool when odometer == S. Default is always RETRACTED."""
from enum import Enum

class State(Enum):
    STANDBY = 0
    WORKING = 1
    FAULT = 2

class Coverage:
    """Continuous stretch of ground that valid frames have actually looked at."""
    def __init__(self):
        self.reset()
    def reset(self):
        self.start = self.end = None
    def add(self, a, b):
        if self.end is None or a > self.end:   # gap: forget older ground
            self.start, self.end = a, b
        else:
            self.end = max(self.end, b)
    def has(self, a, b):
        return self.end is not None and self.start <= a and self.end >= b

class StemMap:
    def __init__(self, merge_mm):
        self.merge, self.stems = merge_mm, []
    def add(self, s):
        # Keep every distinct position inside a cluster as [lo, hi]. Merging only
        # widens the protected interval; it never averages protection away.
        lo = hi = s
        keep = []
        for a, b in self.stems:
            if s >= a - self.merge and s <= b + self.merge:
                lo, hi = min(lo, a), max(hi, b)
            else:
                keep.append((a, b))
        self.stems = sorted(keep + [(lo, hi)])
    def prune(self, behind):
        self.stems = [x for x in self.stems if x[1] >= behind]
    def overlaps(self, a, b, pad):
        return any(lo - pad <= b and hi + pad >= a for lo, hi in self.stems)

class RowController:
    def __init__(self, cfg):
        self.c = cfg
        self.state, self.reason = State.STANDBY, "start"
        self.map, self.cov = StemMap(cfg.merge_mm), Coverage()
        self.last_frame = self.last_hb = None
        self.extend = False

    def heartbeat(self, now_ms):
        self.last_hb = now_ms

    def vision(self, now_ms, odo_at_capture, ahead_mm, valid=True):
        """ahead_mm: list of (distance ahead of tool, confidence)."""
        if not valid:
            self.cov.reset()
            return
        self.last_frame = now_ms
        for d, conf in ahead_mm:
            if conf >= self.c.min_conf:
                self.map.add(odo_at_capture + d)
        self.cov.add(odo_at_capture + self.c.cam_near_mm,
                     odo_at_capture + self.c.cam_far_mm)

    def _stop(self, state, reason):
        self.state, self.reason, self.extend = state, reason, False
        return False

    def fault(self, reason):
        return self._stop(State.FAULT, reason)

    def reset_fault(self):
        if self.state == State.FAULT:
            self.state, self.reason, self.last_hb = State.STANDBY, "reset", None
            self.map.stems.clear(); self.cov.reset(); self.last_frame = None

    def update(self, now_ms, odo, v, armed, hitch_down, estop=False, encoder_ok=True):
        """Call every few ms. Returns True to command the tool INTO the row."""
        c = self.c
        if self.state == State.FAULT:
            return False
        if estop:
            return self.fault("estop")
        if not encoder_ok:
            return self.fault("encoder")
        if v < 0:
            self.map.stems.clear(); self.cov.reset()
            return self._stop(State.STANDBY, "reverse")
        if not (armed and hitch_down):
            self.map.stems.clear(); self.cov.reset()
            return self._stop(State.STANDBY, "disarmed or hitch raised")
        if self.last_hb is not None and now_ms - self.last_hb > c.heartbeat_timeout_ms:
            return self.fault("heartbeat lost")
        if self.last_hb is None:
            return self._stop(State.STANDBY, "no heartbeat")
        if not c.v_min_mm_s <= v <= c.v_max_mm_s:
            return self._stop(State.STANDBY, "speed out of range")
        self.state = State.WORKING
        if self.last_frame is None or now_ms - self.last_frame > c.frame_timeout_ms:
            self.cov.reset()
            return self._stop(State.WORKING, "vision stale")
        pad = c.guard_mm + c.margin_mm
        self.map.prune(odo - pad - 100)
        # Staying in needs room to get out. Entering needs room to go in AND out.
        t = c.t_out_ms if self.extend else c.t_in_ms + c.t_out_ms + c.dwell_ms
        end = odo + v * t / 1000
        if not self.cov.has(odo, end + pad):
            return self._stop(State.WORKING, "ground not seen")
        if self.map.overlaps(odo, end, pad):
            return self._stop(State.WORKING, "crop")
        self.extend, self.reason = True, "clear"
        return True
