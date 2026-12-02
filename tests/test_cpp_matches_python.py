"""Random event streams: the C++ port must make the same decision on every tick."""
import random, shutil, subprocess, pathlib, pytest
from weeder.config import Config
from weeder.control import RowController

ROOT = pathlib.Path(__file__).resolve().parents[1]

@pytest.mark.skipif(not shutil.which("g++"), reason="no g++")
def test_parity(tmp_path):
    exe = tmp_path / "h"
    subprocess.run(["g++", "-std=c++11", "-Wall", "-Werror", "-I", str(ROOT / "firmware"),
                    str(ROOT / "firmware/host_harness.cpp"), "-o", str(exe)], check=True)
    ins, total = 0, 0
    for seed in range(40):
        rng = random.Random(seed); py = RowController(Config())
        lines, want, odo, stem = [], [], 0, 600
        for now in range(0, 6000, 5):
            odo += 2
            if now % 20 == 0 and rng.random() > .002:
                py.heartbeat(now); lines.append(f"H {now}")
            if now % 65 == 0 and rng.random() > .05:
                while stem < odo + 250:
                    stem += rng.randint(203, 500)
                valid = rng.random() > .02
                seen = [(stem - odo + rng.randint(-8, 8), .9)] if stem - odo <= 550 else []
                py.vision(now, odo, seen, valid)
                lines.append(f"V {now} {odo} {int(valid)} {len(seen)} " + " ".join(f"{d} {c}" for d, c in seen))
            if py.state.value == 2 and rng.random() < .02:
                py.reset_fault(); lines.append("R")
            a = rng.random() > .002; h = rng.random() > .002
            e = rng.random() < .0003; enc = rng.random() > .0003
            v = rng.choice([400] * 500 + [0, 900, -1])
            out = py.update(now, odo, v, a, h, e, enc)
            lines.append(f"U {now} {odo} {v} {int(a)} {int(h)} {int(e)} {int(enc)}")
            want.append(f"{int(out)} {py.state.value}")
        got = subprocess.run([str(exe)], input="\n".join(lines), capture_output=True, text=True, check=True).stdout.split("\n")[:-1]
        assert got == want, f"mismatch for seed {seed}"
        total += len(want); ins += sum(w.startswith("1") for w in want)
    assert ins > total * .01   # make sure the 'tool in' path was exercised
