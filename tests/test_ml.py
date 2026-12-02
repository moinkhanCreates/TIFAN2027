from types import SimpleNamespace as NS
import numpy as np, pytest
from ml.convert_cropandweed import convert, parse_rows
from ml.metrics import evaluate, match
from weeder.vision import from_result

def test_convert_classes_and_stem():
    lines, grey = convert([(10, 10, 30, 50, 1, 20, 40), (60, 60, 80, 80, 9, 70, 70),
                           (90, 90, 99, 99, 2, 95, 95)], 100, 100, {1}, set(range(9, 25)))
    assert [l[0] for l in lines] == ["0", "1"] and len(grey) == 1
    assert lines[0].split()[5:] == ["0.200000", "0.400000", "2"]

def test_convert_skips_unknown_over_maize():
    assert convert([(10, 10, 30, 50, 1, 20, 40), (20, 20, 40, 40, 2, 30, 30)], 100, 100, {1}, {9}) is None

def test_parse_header_ok_bad_row_raises(tmp_path):
    p = tmp_path / "a.csv"; p.write_text("Left,Top,Right,Bottom,Label,X,Y\n1,2,3,4,1,2,3\n")
    assert len(parse_rows(p)) == 1
    p.write_text("1,2,3,4,1,2,3\nx,y\n")
    with pytest.raises(ValueError):
        parse_rows(p)

def test_match_one_to_one():
    assert len(match([(0, 0, 0)], [(0, 1, 0, .9), (0, 2, 0, .8)], 5)) == 1

def test_metrics():
    truth = [(0, 0, 0), (0, 100, 0), (1, 50, 0)]
    preds = [(0, 3, 0, .9), (1, 100, 1, .8), (1, 50, 0, .7)]
    m = evaluate([(truth, preds)], .25, .4, 10)
    assert m["maize_recall"] == .5 and m["maize_missed"] == 1
    assert m["weed_pred_on_maize"] == 1 and m["maize_err_p95"] == 3 and m["weed_precision"] == .5

def test_from_result_uses_keypoint_then_box():
    r = NS(boxes=type("B", (), {"__len__": lambda s: 2})(), keypoints=NS(
        xy=np.array([[[5, 6]], [[7, 8]]]), conf=np.array([[.9], [.1]])))
    r.boxes.cls = np.array([0, 1]); r.boxes.conf = np.array([.8, .7])
    r.boxes.xywh = np.array([[1, 1, 2, 2], [3, 4, 2, 2]])
    assert [p[:3] for p in from_result(r)] == [(0, 5, 6), (1, 3, 4)]
