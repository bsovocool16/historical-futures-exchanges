"""k-nearest-neighbour glyph classifier against a hand-labelled glyph set.

Labels: digits '0'-'9', fractions '1/2' '1/4' '3/4' '1/8' '3/8' '5/8' '7/8',
',' '.' '-', '(' and ')' (left/right arcs of a 0 broken by a faint stroke),
'x' for anything else (letters, rule fragments). A few labels hold more than
one character where two printed glyphs touch (e.g. '91').
"""
import numpy as np


def knn(train, labels, query, k=5, chunk=2000):
    """Majority label of the k nearest training rows (ties -> nearest),
    plus the distance to the nearest neighbour and the vote share."""
    out_l, out_d, out_v = [], [], []
    tr = train.astype(np.float32)
    tn = (tr ** 2).sum(1)
    for s in range(0, len(query), chunk):
        q = query[s:s + chunk].astype(np.float32)
        d2 = (q ** 2).sum(1)[:, None] + tn[None, :] - 2 * q @ tr.T
        idx = np.argsort(d2, 1)[:, :k]
        for row, ii in zip(d2, idx):
            labs = labels[ii]
            vals, cnt = np.unique(labs, return_counts=True)
            best = vals[cnt == cnt.max()]
            lab = labs[0] if labs[0] in best else best[0]
            out_l.append(lab)
            out_d.append(float(np.sqrt(max(row[ii[0]], 0))))
            out_v.append(float(cnt.max()) / k)
    return np.array(out_l, dtype=object), np.array(out_d), np.array(out_v)


def classify(model, feat, parts, k=5):
    lab, dist, vote = knn(model["feat"], model["label"], feat, k)
    isf = np.array(["/" in str(l) and " " not in str(l) for l in lab])
    ftrain = np.array(["/" in str(l) and " " not in str(l) for l in model["label"]])
    if isf.any() and ftrain.any():
        fl, fd, fv = knn(model["parts"][ftrain], model["label"][ftrain], parts[isf], k)
        lab[isf] = fl
        vote[isf] = np.minimum(vote[isf], fv)
    return lab, dist, vote


def load_model(path):
    z = np.load(path, allow_pickle=False)
    return {"feat": z["feat"].astype(np.float32), "parts": z["parts"].astype(np.float32), "label": z["label"].astype(object)}
