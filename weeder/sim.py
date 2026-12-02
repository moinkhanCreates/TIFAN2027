"""Kinematic simulator: tests LOGIC and TIMING only. No soil, leaves or real optics."""
import argparse, random
from .config import Config, load
from .control import RowController

def run(cfg, kmh=2.5, length=25000, seed=0, noise_mm=0.0, miss=0.0, drop=0.0,
        fps=15, latency_ms=80, crop_radius=30, camera_dies_at=None, hidden=0.0):
    rng = random.Random(seed)
    stems, s = [], 800.0
    while s < length:
        stems.append(s); s += rng.uniform(203, 254)
    v = kmh / 3.6 * 1000
    unseen = {x for x in stems if rng.random() < hidden}  # never visible
    ctl = RowController(cfg)
    period = 1000 / fps
    next_frame, pending = 0.0, []
    ext, hit, in_ms, work_ms = 0.0, set(), 0, 0
    for now in range(int((length + 300) / v * 1000)):
        odo = v * now / 1000
        if now % 20 == 0:
            ctl.heartbeat(now)
        if now >= next_frame:
            next_frame += period
            dead = camera_dies_at is not None and odo >= camera_dies_at
            if not dead and rng.random() >= drop:
                seen = [(x - odo + rng.gauss(0, noise_mm), 0.9) for x in stems
                        if cfg.cam_near_mm <= x - odo <= cfg.cam_far_mm and x not in unseen and rng.random() >= miss]
                pending.append((now + latency_ms, now, odo, seen))
        while pending and pending[0][0] <= now:
            _, cap, od, seen = pending.pop(0)
            ctl.vision(cap, od, seen)   # age counts from capture time
        cmd = ctl.update(now, odo, v, True, True)
        # tool: linear travel, extension 0 = parked, 1 = fully in the row
        ext = min(1, ext + 1 / cfg.t_in_ms) if cmd else max(0, ext - 1 / cfg.t_out_ms)
        if 800 <= odo <= length:
            work_ms += 1
            in_ms += ext >= 0.99
        if ext > 0.5:
            hit.update(x for x in stems if abs(odo - x) < crop_radius)
    return dict(kmh=kmh, crops=len(stems), crops_hit=len(hit),
                full_depth_time_pct=round(100 * in_ms / max(work_ms, 1), 1))

def main():
    a = argparse.ArgumentParser()
    a.add_argument("--config", default="config.yaml")
    a.add_argument("--seeds", type=int, default=10)
    args = a.parse_args()
    cfg, n = load(args.config), args.seeds
    cases = [("ideal", {}), ("10 mm noise", {"noise_mm": 10}),
             ("20% frames dropped", {"drop": .2}), ("5% per-view misses", {"miss": .05}),
             ("30% per-view misses", {"miss": .3}),
             ("2% crops hidden", {"hidden": .02})]
    print(f"{'case':22}{'km/h':>6}{'crops':>7}{'hit':>6}{'full-depth %':>14}")
    for kmh in (1.5, 2.0, 2.5):
        for name, kw in cases:
            r = [run(cfg, kmh, seed=i, **kw) for i in range(n)]
            print(f"{name:22}{kmh:>6}{sum(x['crops'] for x in r):>7}{sum(x['crops_hit'] for x in r):>6}"
                  f"{sum(x['full_depth_time_pct'] for x in r)/n:>14.1f}")

if __name__ == "__main__":
    main()
