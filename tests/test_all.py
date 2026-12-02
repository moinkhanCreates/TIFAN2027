import numpy as np, pytest
from weeder.config import Config, load
from weeder.control import RowController, State, StemMap, Coverage
from weeder.vision import frame_ok, from_result, GroundMap
from weeder.synthetic import SyntheticStub
from weeder.link import encode, decode
from weeder.sim import run
from weeder.app import render, demo_map

def ready(stems=()):
    """Controller that has seen ground 0..2000 mm."""
    c = RowController(Config())
    for odo in range(-250, 1500, 100):
        c.vision(0, odo, [(s - odo, .9) for s in stems if 250 <= s - odo <= 550])
    c.heartbeat(0)
    return c

def step(c, odo=500, v=400, now=10, **kw):
    a = dict(armed=True, hitch_down=True); a.update(kw)
    return c.update(now, odo, v, **a)

def test_default_retracted():
    assert not step(RowController(Config()))

def test_clear_ground_extends():
    assert step(ready())

def test_crop_retracts():
    assert not step(ready([560]))

@pytest.mark.parametrize("kw", [{"armed": False}, {"hitch_down": False}, {"v": 0}, {"v": 2000}, {"v": -5}])
def test_interlocks(kw):
    c = ready(); assert step(c)
    assert not step(c, **kw)

@pytest.mark.parametrize("kw", [{"estop": True}, {"encoder_ok": False}, {"now": 500}])
def test_faults_latch(kw):
    c = ready()
    assert not step(c, **kw) and c.state == State.FAULT
    c.heartbeat(10)
    assert not step(c)
    c.reset_fault()
    assert not step(c)

def test_stale_vision():
    c = ready(); c.heartbeat(400)
    assert not step(c, now=400) and c.reason == "vision stale"

def test_bad_frame_drops_coverage():
    c = ready(); c.vision(5, 500, [], valid=False)
    assert not step(c)

def test_coverage_gap():
    c = Coverage(); c.add(0, 100); c.add(200, 300)
    assert not c.has(50, 250)

def test_merge_only_widens():
    m = StemMap(60)
    for s in (100, 130, 80):
        m.add(s)
    assert m.stems == [(80, 130)]

def test_low_conf_ignored():
    c = RowController(Config()); c.vision(0, 0, [(300, .1)])
    assert c.map.stems == []

def test_link():
    f = encode("H,1")
    assert decode(f) == "H,1"
    assert decode(f.replace(b"H,1", b"H,2")) is None
    assert decode(b"junk") is None

def test_covered_camera_rejected():
    assert not frame_ok(np.zeros((480, 640, 3), np.uint8))

def test_synthetic_demo_pipeline():
    cfg = Config()
    img = render(cfg, 0, [(400, 0)], [(300, 120)])
    d = SyntheticStub().detect(img)
    assert frame_ok(img) and len(d) == 1
    assert abs(demo_map(cfg)(d[0][0], d[0][1])[1] - 400) < 3

def test_homography():
    g = GroundMap([(0, 0), (640, 0), (640, 480), (0, 480)], [(-200, 550), (200, 550), (200, 250), (-200, 250)])
    assert g(320, 240) == pytest.approx((0, 400), abs=.01)

@pytest.mark.parametrize("seed", range(5))
def test_sim_no_hits_ideal(seed):
    assert run(Config(), 2.0, seed=seed)["crops_hit"] == 0

def test_sim_camera_dies_no_hits():
    r = run(Config(), 2.0, camera_dies_at=5000)
    assert r["crops_hit"] == 0

def test_config_rejects_typo(tmp_path):
    p = tmp_path / "c.yaml"; p.write_text("gaurd_mm: 5\n")
    with pytest.raises(ValueError):
        load(p)
