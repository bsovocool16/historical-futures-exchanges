"""Glyph segmentation and features for printed table cells.

A cell window is taken around a row's centre. Ink components are assigned to
the row by their vertical centre, the row's own text line is re-measured from
its full-height digits (pages are slightly warped, so a global row centre can
be a few px off), and components are grouped into glyphs: components whose
x-ranges overlap belong together (a printed fraction's numerator, bar and
denominator overlap in x), and pieces <= MERGE_GAP px apart are joined (faint
thin strokes split a 0 into two arcs). Separate digits sit 3-6 px apart.
"""
import cv2
import numpy as np

FEAT_W, FEAT_H = 14, 20
INK = 215
MERGE_GAP = 2
MAX_GLYPH_W = 30
DIGIT_H = (14, 26)
SPLIT_W = None  # glyphs at least this wide are touching neighbours: cut them at the thinnest column
SPLIT_FLAT_W = None  # also cut glyphs this wide that do not reach below the digit line (touching digit
#                      pairs in condensed type; printed fractions hang below the line and are left alone)
FRAC_MAX_W = None  # a short piece (fraction numerator) joins the piece right after it up to this width
LINE_H = None  # fixed digit height: the line top is then baseline - LINE_H (robust to stray tall ink)
RULE_H = 999  # ink at least this tall is a (double) column rule whatever its width
MERGER = None  # optional fn(lab, group, line) -> bool: is this pair of pieces one printed fraction?
SPLITTER = None  # optional (min_w, fn(lab, group, line) -> bool) deciding if a wide glyph is two touching digits
SPLIT_RUN_PENALTY = None  # if set, a cut column crossing 2+ separate ink runs (the hollow of a 0, 6, 8 or 9) costs this much more
FRAC_GAP = None  # fraction halves split by a faint bar may lie this far apart (default MERGE_GAP)
DASH_NOMERGE = False  # a dash (short, wide) is never joined to a neighbour by the MERGE_GAP rule
ARC_MAX_W = None  # two narrow tall pieces (<= this wide, <= 4 px apart) are halves of one broken digit
THIN_RULE_H = 30  # ink <= 3 px wide and at least this tall is a fragment of a column rule
MIN_GLYPH_W = 0  # narrower glyphs are dropped (rule fragments; no digit is this thin)
ARC_GAP = 4  # widest gap between the two halves of a broken digit (ARC_MAX_W)
COMMA_NOMERGE = False  # a comma (narrow piece hanging from the baseline) is never joined to a neighbour by a gap rule
INT_PITCH = None  # fixed digit advance (px): a cell that starts with a full-height digit has its first
#                   INT_DIGITS digits cut at this pitch instead of by connected components (broken type,
#                   where a 0 prints as '()' and digits touch); the cut is moved to the emptiest column
#                   within +/- PITCH_SLACK px of the nominal one
INT_DIGITS = 2
SPLIT_LEFT_RUN = None  # (min_w, run): also cut a glyph at least min_w px wide whose left 5 columns hold
#                        an unbroken ink run `run` px tall: a full digit touching a fraction or a digit
#                        (a fraction's left side is a numerator over a slash end, no tall run)
SLIVER_W = None  # a full-height piece at most this wide joins the full-height piece right after it
SLIVER_DIGIT_W = 18  # (within 2 px, together no wider than this): a digit's left edge broken off
NUM_DEN_MERGE = None  # if set (px), after splitting: a piece ending at least this far above the baseline
#                       (a numerator, with or without its slash) joins the next piece if that one reaches
#                       the baseline (the denominator), within FRAC_MAX_W and FRAC_GAP (MPLS 1899-1900); any
#                       other pair of pieces <= 13 px wide joins if MERGER reads the two as one fraction
PITCH_SLACK = 3
LINE_AT_CY = None  # LINE_H set: when fewer than two full-height pieces are found (broken type, where digits
#                    fall apart into short pieces and the tall pieces are fraction halves), the text line is
#                    centred on the row centre plus this offset instead of on the tall pieces
LINE_TALL = 99  # LINE_AT_CY: pieces more than this many px taller than LINE_H (ink run together with the
#                 neighbouring rows) do not place the line
FRAC_DESC = None  # INT_PITCH: a number after a dash whose ink reaches this many px below the line and that is no
#                   wider than FRAC_MAX_W is a fraction on its own (its denominator descends), not two digits
PITCH_SPECKS = False  # with INT_PITCH: specks (<= 5 px) and thin slivers between the first and last
#                       piece of the cell are kept as ink of the cut glyphs (faint fraction numerators
#                       print as specks; MPLS 1897-98); slivers are dropped only near the window edge
DOLLAR_GAP = None  # with INT_PITCH: a number whose first piece is a narrow full-height '1' (<= DOLLAR_W px)
DOLLAR_W = 12      # followed by a gap of >= DOLLAR_GAP px (the decimal point, dropped as a speck) is a
#                    price of $1 or more printed '1.05'; the '1' is its own glyph and the pitch cut starts
#                    after the point (MPLS 1897-98); what follows must be at least INT_DIGITS digits
#                    wide. 1898 prints '100 3/4' with no point, so its layout sets a small gap
INT_SPLIT_GAP = None  # with INT_PITCH: also split a number where its ink has a gap at least this wide; a
#                       full-height piece no wider than INT_PITCH before such a gap is one glyph (the dollar
#                       figure of '1 30', set apart by a space; MPLS 1888)
INT_RUNS = ()  # with INT_PITCH: columns holding whole numbers (receipts '107,730'), which are split at their
#                commas and each run of figures cut into round(width / INT_PITCH) equal slots (MPLS 1888)
CELL_COLUMN = None  # column name of the cell being segmented (set by extract_glyphs.py)


def _is_comma(c, line, comps):
    """A small narrow piece in the lower part of the line that no other piece
    overlaps in x (the bottom piece of a broken figure has its top above it)."""
    lh = line[1] - line[0]
    return (c["x1"] - c["x0"] <= 8 and c["y1"] - c["y0"] <= 10 and c["y0"] >= line[0] + 0.55 * lh
            and not any(d is not c and d["x0"] <= c["x1"] and d["x1"] >= c["x0"] for d in comps))


def _int_runs(lab, seg, line):
    """Plan for a whole number in fixed-pitch broken type: commas are glyphs of
    their own; the figures between them are cut into slots of INT_PITCH, the
    last ending at the run's ink (right-aligned figures), each cut moved to
    the least-inked column within +/- PITCH_SLACK."""
    plan, run = [], []
    parts = []
    for c in sorted(seg, key=lambda c: c["x0"]):
        if _is_comma(c, line, seg):
            parts.append(run)
            parts.append(c)
            run = []
        else:
            run.append(c)
    parts.append(run)
    for p in parts:
        if isinstance(p, dict):
            plan.append(("ids", [p["id"]]))
            continue
        if not p:
            continue
        ids = [c["id"] for c in p]
        m = np.isin(lab, ids)
        x0 = min(c["x0"] for c in p)
        x1 = max(c["x1"] for c in p)
        n = max(1, int(round((x1 - x0 + 3) / INT_PITCH)))
        if n > 4:
            return None
        prof = m[max(line[0] - 2, 0):line[1] + 3].sum(0)
        start = x1 + 1 - n * INT_PITCH  # figures are set right-aligned: the last slot ends at the ink
        cuts = [x0]
        for k in range(1, n):
            nom = int(round(start + k * INT_PITCH))
            lo, hi = max(nom - PITCH_SLACK, x0 + 1), min(nom + PITCH_SLACK + 1, x1)
            cuts.append(min(range(lo, hi), key=lambda x: (prof[x], abs(x - nom))) if hi > lo else nom)
        cuts.append(x1 + 1)
        plan += [("cut", m, a, b) for a, b in zip(cuts[:-1], cuts[1:])]
    return plan


def _box(lab, ids):
    ys, xs = np.nonzero(np.isin(lab, ids))
    return {"x0": int(xs.min()), "x1": int(xs.max()) + 1, "y0": int(ys.min()), "y1": int(ys.max()) + 1, "ids": list(ids)}


def _pitch_cell(lab, comps, line):
    """Whole-cell segmentation for broken, tightly set type (INT_PITCH set).

    The cell is split at dashes into numbers. A number that starts with a
    full-height digit and is at least two digits wide has its first INT_DIGITS
    digits cut at the fixed pitch; whatever ink follows (up to the next dash)
    is one glyph, the fraction. A number that does not start with a full digit
    is one glyph (a fraction on its own, as in '61 1/8-1/4'). Returns None when
    the cell does not look like that (leader dots, letters, something before
    the first digit), so the caller falls back to component grouping."""
    lh = line[1] - line[0]

    def is_dash(c):
        h, w = c["y1"] - c["y0"], c["x1"] - c["x0"]
        return h <= 6 and w >= 1.4 * h and w >= (6 if PITCH_SPECKS else 5) and line[0] + 0.4 * lh <= (c["y0"] + c["y1"]) / 2 <= line[0] + 0.75 * lh

    W = lab.shape[1]
    # leave out slivers of column rules and ink cut by the window edge
    comps = sorted((c for c in comps if not (c["x1"] - c["x0"] <= 3 and c["y1"] - c["y0"] >= 6
                                             and (not PITCH_SPECKS or c["x0"] <= 6 or c["x1"] >= W - 6))
                    and not ((c["x0"] <= 1 or c["x1"] >= W - 1) and c["x1"] - c["x0"] <= 6)), key=lambda c: c["x0"])
    if not comps:
        return None
    top, bot = max(line[0] - 5, 0), line[1] + 6  # rows kept in cut glyphs (not the neighbouring rows' ink)

    def starts_full(m, x0):
        ys = np.nonzero(m[top:bot, x0:x0 + max(int(0.8 * INT_PITCH), 1)].any(1))[0] + top
        return len(ys) > 0 and ys.min() <= line[0] + 0.35 * lh and ys.max() >= line[1] - 5

    allm = np.isin(lab, [c["id"] for c in comps])
    if not starts_full(allm, comps[0]["x0"]):
        return None
    segs, cur, gapped = [], [], set()  # gapped: indices of segments that follow a wide gap ("1 30")
    plan = []  # ("ids", ids) for a whole component, or ("cut", mask, a, b) for pixels in [a, b)
    if INT_RUNS and CELL_COLUMN in INT_RUNS:  # a whole number such as receipts '107,730'
        plan = _int_runs(lab, comps, line)
        if plan is None:
            return None
        comps = []
    for c in comps:
        if is_dash(c):
            segs.append(cur)
            segs.append([c])
            cur = []
        elif INT_SPLIT_GAP and cur and c["x0"] - max(d["x1"] for d in cur) >= INT_SPLIT_GAP:
            segs.append(cur)
            cur = [c]
            gapped.add(len(segs))
        else:
            cur.append(c)
    segs.append(cur)
    for si, seg in enumerate(segs):
        if not seg:
            continue
        if len(seg) == 1 and is_dash(seg[0]):
            plan.append(("ids", [seg[0]["id"]]))
            continue
        if (DOLLAR_GAP and len(seg) > 1 and seg[0]["x1"] - seg[0]["x0"] <= DOLLAR_W
                and seg[1]["x0"] - seg[0]["x1"] >= DOLLAR_GAP
                and max(c["x1"] for c in seg[1:]) - seg[1]["x0"] >= INT_DIGITS * INT_PITCH - 4
                and starts_full(np.isin(lab, [seg[0]["id"]]), seg[0]["x0"])):
            plan.append(("ids", [seg[0]["id"]]))
            seg = seg[1:]
            dollar = True
        else:
            dollar = False
        ids = [c["id"] for c in seg]
        m = np.isin(lab, ids)
        x0 = min(c["x0"] for c in seg)
        x1 = max(c["x1"] for c in seg)
        sf = starts_full(m, x0)
        if FRAC_DESC is not None and si > 0 and x1 - x0 <= (FRAC_MAX_W or 32) \
                and max(c["y1"] for c in seg) >= line[1] + FRAC_DESC:
            sf = False
        if (INT_SPLIT_GAP and sf and x1 - x0 <= INT_PITCH and si + 1 < len(segs) and segs[si + 1]
                and not (len(segs[si + 1]) == 1 and is_dash(segs[si + 1][0]))):
            plan.append(("ids", ids))  # '1' of '1 30'
            continue
        if sf and (x1 - x0 >= INT_DIGITS * INT_PITCH - (4 if si == 0 or dollar else 1)
                   or (si in gapped and x1 - x0 >= INT_PITCH + 8)):  # '11' after '1 ': ones are narrow
            prof = m[max(line[0] - 2, 0):line[1] + 3].sum(0)
            cuts = [x0]
            for k in range(1, INT_DIGITS + 1):
                nom = int(round(x0 + k * INT_PITCH))
                lo, hi = nom - PITCH_SLACK, min(nom + PITCH_SLACK + 1, x1)
                if hi <= lo:
                    cuts.append(x1)
                    continue
                cuts.append(min(range(lo, hi), key=lambda x: (prof[x], abs(x - nom))))
            if x1 - cuts[-1] > (FRAC_MAX_W or 32):
                return None
            if x1 - cuts[-1] <= 3:  # a sliver of the last digit past the cut, not a fraction
                cuts[-1] = x1 + 1
            else:
                cuts.append(x1 + 1)
        elif si == 0:
            return None  # a lone digit or something narrower than a price: not this layout
        else:
            if x1 - x0 > (FRAC_MAX_W or 32):
                return None
            cuts = [x0, x1 + 1]
        for a, b in zip(cuts[:-1], cuts[1:]):
            plan.append(("cut", m, a, b))
    groups = []
    nxt = int(lab.max()) + 1
    for step in plan:
        if step[0] == "ids":
            groups.append(_box(lab, step[1]))
            continue
        _, m, a, b = step
        sel = m & (lab > 0)
        sel[:, :a] = False
        sel[:, b:] = False
        sel[:top] = False
        sel[bot:] = False
        if not sel.any():
            continue
        lab[sel] = nxt
        g = _box(lab, [nxt])
        nxt += 1
        if (g["y1"] - g["y0"]) >= 4 or (g["x1"] - g["x0"]) >= 4:
            groups.append(g)
    return groups or None


def components(win):
    bw = (win < INK).astype(np.uint8)
    n, lab, st, _ = cv2.connectedComponentsWithStats(bw, connectivity=8)
    comps = []
    for i in range(1, n):
        x, y, w, h, a = (int(v) for v in st[i])
        comps.append({"x0": x, "x1": x + w, "y0": y, "y1": y + h, "cy": y + h / 2, "area": a, "id": i})
    return comps, lab


def _is_dot(c):
    return (c["x1"] - c["x0"]) <= 5 and (c["y1"] - c["y0"]) <= 5


def _is_rule(c):
    w, h = c["x1"] - c["x0"], c["y1"] - c["y0"]
    return (w <= 4 and h >= 30) or (w <= 3 and h >= THIN_RULE_H) or (w <= 10 and h >= RULE_H)


def segment(win, cy, half_pitch=14.5):
    """Glyphs of the text line centred near `cy` (window coordinates).

    Returns (glyphs, labels, line) where line = (top, bottom) of the row's
    full-height digits, or None when the cell holds no digit-sized ink."""
    cy0 = cy
    comps, lab = components(win)
    comps = [c for c in comps if not _is_rule(c)]
    tall = [c for c in comps if DIGIT_H[0] <= c["y1"] - c["y0"] <= DIGIT_H[1] and abs(c["cy"] - cy) < half_pitch]
    if tall:
        cy = float(np.median([c["cy"] for c in tall]))
        bot = int(np.median([c["y1"] for c in tall]))
        line = (bot - LINE_H, bot) if LINE_H else (int(np.median([c["y0"] for c in tall])), bot)
    else:
        line = None
    if LINE_AT_CY is not None and LINE_H and any(c["y1"] - c["y0"] >= 8 and abs(c["cy"] - cy0) < half_pitch for c in comps):
        full = [c for c in comps if LINE_H - 4 <= c["y1"] - c["y0"] <= LINE_H + LINE_TALL and abs(c["cy"] - cy0) < half_pitch]
        if len(full) >= 2:
            bot = int(np.median([c["y1"] for c in full]))
        else:
            bot = int(round(cy0 + LINE_AT_CY + LINE_H / 2))
        line = (bot - LINE_H, bot)
        cy = bot - LINE_H / 2
    mine = [c for c in comps if abs(c["cy"] - cy) < half_pitch]
    big = [c for c in mine if not _is_dot(c)]
    small = [c for c in mine if _is_dot(c)]
    for s in small:  # specks inside a glyph's x-range are fragments of it
        if any(s["x0"] < b["x1"] + 1 and s["x1"] > b["x0"] - 1 for b in big):
            big.append(s)
    big.sort(key=lambda c: c["x0"])
    mid = (line[0] + line[1]) / 2 if line else cy
    groups = []
    if INT_PITCH and line:
        whole = INT_RUNS and CELL_COLUMN in INT_RUNS  # commas and specks of broken figures count too
        pc = big
        if PITCH_SPECKS and not whole:
            solid = [c for c in big if not _is_dot(c)]
            if solid:
                lo, hi = min(c["x0"] for c in solid), max(c["x1"] for c in solid)
                have = {c["id"] for c in big}
                pc = big + [c for c in small if c["id"] not in have and c["x0"] >= lo and c["x1"] <= hi]
        pitched = _pitch_cell(lab, sorted(mine, key=lambda c: c["x0"]) if whole else pc, line)
        if pitched is not None:
            return pitched, lab, line
    def dash(g):
        if COMMA_NOMERGE and line and g["x1"] - g["x0"] <= 7 and g["y1"] >= line[1] + 2 and g["y0"] >= line[1] - 7:
            return True  # a comma: kept apart like a dash (MPLS 1886 receipts)
        return DASH_NOMERGE and g["y1"] - g["y0"] <= 6 and g["x1"] - g["x0"] >= 2 * (g["y1"] - g["y0"])
    for c in big:
        gap_ok = groups and not dash(c) and not dash(groups[-1]) and c["x0"] - groups[-1]["x1"] <= MERGE_GAP
        if groups and c["x0"] < groups[-1]["x1"] - 1:
            g = groups[-1]
        elif gap_ok and c["x1"] - groups[-1]["x0"] <= MAX_GLYPH_W:
            g = groups[-1]
        elif (FRAC_MAX_W and gap_ok and c["x1"] - groups[-1]["x0"] <= FRAC_MAX_W
              and (groups[-1]["y1"] <= mid + 3 or c["y0"] >= mid - 3)):
            g = groups[-1]  # halves of a fraction broken along its bar: numerator above / denominator below mid-line
        else:
            groups.append({"x0": c["x0"], "x1": c["x1"], "y0": c["y0"], "y1": c["y1"], "ids": [c["id"]]})
            continue
        g["x1"] = max(g["x1"], c["x1"]); g["y0"] = min(g["y0"], c["y0"]); g["y1"] = max(g["y1"], c["y1"])
        g["ids"].append(c["id"])
    groups = [g for g in groups if ((g["y1"] - g["y0"]) >= 6 or (g["x1"] - g["x0"]) >= 6) and g["x1"] - g["x0"] >= MIN_GLYPH_W]
    if ARC_MAX_W and line:  # left and right halves of a digit whose thin strokes did not print
        lh, out = line[1] - line[0], []
        for g in groups:
            p = out[-1] if out else None
            if (p and not dash(p) and not dash(g) and g["x0"] - p["x1"] <= ARC_GAP
                    and max(p["x1"] - p["x0"], g["x1"] - g["x0"]) <= ARC_MAX_W
                    and max(p["y1"] - p["y0"], g["y1"] - g["y0"]) >= 0.8 * lh
                    and min(p["y1"] - p["y0"], g["y1"] - g["y0"]) >= 0.4 * lh
                    and abs(p["y1"] - line[1]) <= 3 and abs(g["y1"] - line[1]) <= 3):
                p["x1"] = g["x1"]; p["y0"] = min(p["y0"], g["y0"]); p["y1"] = max(p["y1"], g["y1"])
                p["ids"] += g["ids"]
            else:
                out.append(g)
        groups = out
    if SLIVER_W and line:  # the thin left edge of a digit broken off its body (MPLS 1899-1900 6s and 0s)
        lh, out = line[1] - line[0], []
        for g in groups:
            p = out[-1] if out else None
            if (p and not dash(p) and not dash(g) and p["x1"] - p["x0"] <= SLIVER_W and g["x0"] - p["x1"] <= 2
                    and g["x1"] - p["x0"] <= SLIVER_DIGIT_W
                    and min(p["y1"] - p["y0"], g["y1"] - g["y0"]) >= 0.6 * lh
                    and abs(p["y1"] - line[1]) <= 3 and abs(g["y1"] - line[1]) <= 3
                    and abs(p["y0"] - line[0]) <= 4 and abs(g["y0"] - line[0]) <= 4):
                p["x1"] = g["x1"]; p["y0"] = min(p["y0"], g["y0"]); p["y1"] = max(p["y1"], g["y1"])
                p["ids"] += g["ids"]
            else:
                out.append(g)
        groups = out
    if FRAC_MAX_W and line:  # left / right halves of a fraction split down its bar: both reach below the digits
        out = []
        for g in groups:
            p = out[-1] if out else None
            cand = (p and not dash(p) and not dash(g) and g["x0"] - p["x1"] <= (FRAC_GAP or MERGE_GAP)
                    and g["x1"] - p["x0"] <= FRAC_MAX_W
                    # across a wider gap only a numerator (above the baseline) and a
                    # denominator (reaching below it) can be one fraction
                    and (g["x0"] - p["x1"] <= MERGE_GAP or (p["y0"] <= line[0] + 3 and g["y1"] >= line[1] + 2)))
            if cand:
                u = {"x0": p["x0"], "x1": max(p["x1"], g["x1"]), "y0": min(p["y0"], g["y0"]),
                     "y1": max(p["y1"], g["y1"]), "ids": p["ids"] + g["ids"]}
                cand = (min(p["y1"], g["y1"]) >= line[1] + 3
                        or (MERGER is not None and u["y1"] - u["y0"] >= line[1] - line[0] + 2 and MERGER(lab, u, line)))
            if cand:
                p["x1"] = max(p["x1"], g["x1"]); p["y0"] = min(p["y0"], g["y0"]); p["y1"] = max(p["y1"], g["y1"])
                p["ids"] += g["ids"]
            else:
                out.append(g)
        groups = out
    if line is None:
        line = (int(cy) - 8, int(cy) + 9)
    if SPLIT_W or SPLITTER or SPLIT_FLAT_W:
        out = []
        todo = list(groups)
        while todo:
            g = todo.pop(0)
            w = g["x1"] - g["x0"]
            wide = SPLIT_W and w >= SPLIT_W
            if not wide and SPLIT_FLAT_W and w >= SPLIT_FLAT_W and g["y1"] <= line[1] + 1:
                wide = True
            if not wide and SPLIT_LEFT_RUN and w >= SPLIT_LEFT_RUN[0]:
                wide = _left_run(lab, g) >= SPLIT_LEFT_RUN[1]
            if not wide and SPLITTER and w >= SPLITTER[0]:
                wide = SPLITTER[1](lab, g, line)
            if not wide:
                out.append(g)
                continue
            a, b = _split(lab, g)
            a["sid"] = b["sid"] = (g["x0"], g["x1"])  # halves of one cut: NUM_DEN_MERGE leaves them apart
            todo[:0] = [a, b]
        groups = out
    if NUM_DEN_MERGE and line:
        out = []
        for g in groups:
            p = out[-1] if out else None
            high = p and p["y1"] <= line[1] - NUM_DEN_MERGE and p["y0"] <= line[0] + 4  # a numerator
            num = high
            near = (p and not dash(p) and not dash(g) and g["x1"] - p["x0"] <= (FRAC_MAX_W or 32)
                    and not ("sid" in p and p.get("sid") == g.get("sid"))
                    # a numerator may stand off its denominator piece by FRAC_GAP, which need only reach the baseline
                    and g["x0"] - p["x1"] <= ((FRAC_GAP or 4) if high else 4) and g["y1"] >= line[1] - 1)
            if near and not high:  # any other two narrow pieces (numerator + slash, denominator): ask the fraction model
                num = (MERGER is not None and max(p["x1"] - p["x0"], g["x1"] - g["x0"]) <= 13
                       and MERGER(lab, {"x0": p["x0"], "x1": max(p["x1"], g["x1"]), "y0": min(p["y0"], g["y0"]),
                                        "y1": max(p["y1"], g["y1"]), "ids": p["ids"] + g["ids"]}, line))
            if near and num:
                p["x1"] = max(p["x1"], g["x1"]); p["y0"] = min(p["y0"], g["y0"]); p["y1"] = max(p["y1"], g["y1"])
                p["ids"] += g["ids"]
            else:
                out.append(g)
        groups = out
    if line is None:
        line = (int(cy) - 8, int(cy) + 9)
    return groups, lab, line


def _left_run(lab, g, cols=5):
    """Longest run of rows with ink in the glyph's left `cols` columns."""
    rows = np.isin(lab[:, g["x0"]:g["x0"] + cols], g["ids"]).any(1)
    best = run = 0
    for v in rows:
        run = run + 1 if v else 0
        best = max(best, run)
    return best


def _split(lab, g, margin=10):
    """Cut a group of touching glyphs at its thinnest column (nearest the
    middle on ties); pixels right of the cut get fresh component ids."""
    m = np.isin(lab, g["ids"])
    prof = m[:, g["x0"]:g["x1"]].sum(0).astype(float)
    w = g["x1"] - g["x0"]
    lo, hi = margin, w - margin
    if hi <= lo:
        lo, hi = w // 3, max(w - w // 3, w // 3 + 1)
    mid = (w - 1) / 2
    cost = prof.copy()
    if SPLIT_RUN_PENALTY:
        col = m[:, g["x0"]:g["x1"]].astype(np.int8)
        runs = (np.diff(col, axis=0) == 1).sum(0) + col[0]
        cost += SPLIT_RUN_PENALTY * np.maximum(runs - 1, 0)
    cut = g["x0"] + min(range(lo, hi), key=lambda x: (cost[x], abs(x - mid)))
    right_ids = []
    nxt = int(lab.max()) + 1
    for i in g["ids"]:
        sel = (lab == i)
        sel[:, :cut] = False
        if sel.any():
            lab[sel] = nxt
            right_ids.append(nxt)
            nxt += 1
    left_ids = [i for i in g["ids"] if (lab == i).any()]

    def box(ids):
        ys, xs = np.nonzero(np.isin(lab, ids))
        return {"x0": int(xs.min()), "x1": int(xs.max()) + 1, "y0": int(ys.min()), "y1": int(ys.max()) + 1, "ids": ids}
    return box(left_ids), box(right_ids)


def glyph_mask(lab, g):
    return np.isin(lab, g["ids"])


def feature(lab, g, line):
    """Glyph ink cropped to its x-range and to the row's digit line +/- 5 px,
    resized to FEAT_W x FEAT_H, plus width/height/vertical position."""
    top, bot = line[0] - 5, line[1] + 5
    m = glyph_mask(lab, g).astype(np.float32)
    top = max(top, 0)
    crop = m[top:bot, g["x0"]:g["x1"]]
    bm = cv2.resize(crop, (FEAT_W, FEAT_H), interpolation=cv2.INTER_AREA)
    lh = max(line[1] - line[0], 1)
    w = g["x1"] - g["x0"]
    extra = np.array([w / lh, (g["y1"] - g["y0"]) / lh, (g["y0"] - line[0]) / lh, (g["y1"] - line[1]) / lh], np.float32)
    return np.concatenate([bm.ravel(), extra * 3])


def fraction_parts(win, lab, g, line, size=12):
    """Numerator (upper-left) and denominator (lower-right) crops of a printed
    fraction glyph, each resized to size x size."""
    m = glyph_mask(lab, g).astype(np.float32)
    x0, x1 = g["x0"], g["x1"]
    y0, y1 = g["y0"], g["y1"]
    w, h = x1 - x0, y1 - y0
    num = m[y0:y0 + max(int(h * 0.55), 1), x0:x0 + max(int(w * 0.55), 1)]
    den = m[y0 + int(h * 0.45):y1, x0 + int(w * 0.45):x1]
    f = lambda a: cv2.resize(a, (size, size), interpolation=cv2.INTER_AREA).ravel()
    return f(num), f(den)


def render(win, lab, g, line, scale=2):
    m = glyph_mask(lab, g)
    img = np.where(m, win, 255).astype(np.uint8)
    top = max(line[0] - 6, 0)
    img = img[top:line[1] + 6, max(g["x0"] - 1, 0):g["x1"] + 1]
    return cv2.resize(img, None, fx=scale, fy=scale, interpolation=cv2.INTER_NEAREST)
