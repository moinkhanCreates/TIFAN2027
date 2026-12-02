"""Crop-safety metrics on STEM POINTS. Items: (cls, x, y) truth; (cls, x, y, conf) predictions.
cls 0 = maize, 1 = weed."""
import math

def match(truth, preds, tol):
    """Greedy one-to-one, highest confidence first. Returns [(pred_i, truth_i, dist)]."""
    used, pairs = set(), []
    for i in sorted(range(len(preds)), key=lambda i: -preds[i][3]):
        best = None
        for j, t in enumerate(truth):
            d = math.dist(preds[i][1:3], t[1:3])
            if j not in used and d <= tol and (best is None or d < best[1]):
                best = (j, d)
        if best:
            used.add(best[0]); pairs.append((i, best[0], best[1]))
    return pairs

def evaluate(images, conf_maize, conf_weed, tol):
    """images: iterable of (truth, preds). tol in the same units as the points."""
    n = dict(maize=0, weed=0, maize_hit=0, weed_hit=0, maize_pred=0, weed_pred=0, weed_on_maize=0)
    err = []
    for truth, preds in images:
        preds = [p for p in preds if p[3] >= (conf_maize if p[0] == 0 else conf_weed)]
        for cls, name in ((0, "maize"), (1, "weed")):
            t = [q for q in truth if q[0] == cls]
            p = [q for q in preds if q[0] == cls]
            m = match(t, p, tol)
            n[name] += len(t); n[name + "_pred"] += len(p); n[name + "_hit"] += len(m)
            if cls == 0:
                err += [d for *_, d in m]
        # true maize plants that have a weed prediction on their stem (dangerous for targeting)
        weeds = [p for p in preds if p[0] == 1]
        n["weed_on_maize"] += len(match([q for q in truth if q[0] == 0], weeds, tol))
    ratio = lambda a, b: a / b if b else float("nan")
    err.sort()
    return {
        "maize_recall": ratio(n["maize_hit"], n["maize"]),
        "maize_missed": n["maize"] - n["maize_hit"],
        "maize_precision": ratio(n["maize_hit"], n["maize_pred"]),
        "maize_err_p95": err[math.ceil(.95 * len(err)) - 1] if err else float("nan"),
        "maize_err_max": err[-1] if err else float("nan"),
        "weed_recall": ratio(n["weed_hit"], n["weed"]),
        "weed_precision": ratio(n["weed_hit"], n["weed_pred"]),
        "weed_pred_on_maize": n["weed_on_maize"],
    }
