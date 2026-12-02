from dataclasses import dataclass, fields
import yaml

@dataclass
class Config:
    guard_mm: float = 50
    margin_mm: float = 15
    t_in_ms: float = 70
    t_out_ms: float = 70
    dwell_ms: float = 5
    v_min_mm_s: float = 100
    v_max_mm_s: float = 750
    frame_timeout_ms: float = 300
    heartbeat_timeout_ms: float = 100
    cam_near_mm: float = 250
    cam_far_mm: float = 550
    merge_mm: float = 60
    min_conf: float = 0.35

def load(path):
    with open(path) as f:
        data = yaml.safe_load(f) or {}
    bad = set(data) - {x.name for x in fields(Config)}
    if bad:
        raise ValueError(f"unknown config keys: {bad}")
    return Config(**data)
