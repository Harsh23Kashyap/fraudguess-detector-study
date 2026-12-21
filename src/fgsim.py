"""Synthetic card transactions, planted lockstep bursts, FraudGuess per-card features and detectors.

The background generator is our own (stated assumptions in PROTOCOL.md), not the institution's data.
Times are integer seconds; amounts are integer cents.
"""
import os
import subprocess
import tempfile

import numpy as np

DAY = 86400
WINDOW_DAYS = 30
BURST_TYPES = ("MG-t", "MG-$", "Small-$")


def background(n_cards, seed, return_kind=False):
    """Honest cards over a 30-day window.

    Mixture: 85% ordinary cards, 10% recurring-payment cards (a few fixed amounts repeat),
    5% busy small-amount cards (transit style taps). The last two put honest cards near the
    MG-$ and Small-$ regions so false alarms are possible. With return_kind, also returns the
    kind per card (0 ordinary, 1 recurring, 2 small-amount).
    """
    rng = np.random.default_rng(seed)
    kind = rng.choice(3, size=n_cards, p=[0.85, 0.10, 0.05])
    n_tx = rng.negative_binomial(2, 2 / (2 + 25), size=n_cards) + 1
    n_tx[kind == 2] = rng.negative_binomial(3, 3 / (3 + 60), size=(kind == 2).sum()) + 5
    cards, times, amounts = [], [], []
    for c in range(n_cards):
        m = int(n_tx[c])
        day = rng.integers(0, WINDOW_DAYS, size=m)
        hour = np.clip(rng.normal(14, 4, size=m), 0, 23.999)
        t = day * DAY + (hour * 3600).astype(np.int64)
        if kind[c] == 0:
            amt = np.round(np.exp(rng.normal(np.log(rng.uniform(8, 80)), 1.0, size=m)) * 100)
        elif kind[c] == 1:
            fixed = np.round(rng.uniform(5, 120, size=rng.integers(1, 4)) * 100)
            amt = np.where(rng.random(m) < 0.6, rng.choice(fixed, size=m),
                           np.round(np.exp(rng.normal(np.log(30), 1.0, size=m)) * 100))
        else:
            fare = np.round(rng.uniform(1.5, 3.5) * 100)
            amt = np.where(rng.random(m) < 0.8, fare, np.round(rng.uniform(1, 15, size=m) * 100))
        cards.append(np.full(m, c))
        times.append(t)
        amounts.append(np.maximum(amt, 1).astype(np.int64))
    data = (np.concatenate(cards), np.concatenate(times), np.concatenate(amounts))
    return (data, kind) if return_kind else data


def burst(kind, size, jitter, rng):
    """One planted card's transactions: `size` transactions of one lockstep shape.

    MG-t: fixed 5 s gap (the paper's example rate) plus uniform integer jitter in [-jitter, jitter], varied amounts.
    MG-$: one repeated amount ($0.99, the amount of the paper's card '93522'), times spread over a day.
    Small-$: small round amounts ($1, $1.50, $2, as the paper's card '6269035'), gaps near 15 s plus jitter.
    """
    start = int(rng.integers(0, (WINDOW_DAYS - 1) * DAY))
    if kind == "MG-t":
        gaps = np.maximum(5 + rng.integers(-jitter, jitter + 1, size=size - 1), 1)
        amt = np.round(np.exp(rng.normal(np.log(40), 1.0, size=size)) * 100)
    elif kind == "MG-$":
        gaps = rng.integers(60, 3600, size=size - 1) + rng.integers(-jitter, jitter + 1, size=size - 1)
        amt = np.full(size, 99)
    elif kind == "Small-$":
        gaps = np.maximum(15 + rng.integers(-jitter, jitter + 1, size=size - 1), 1)
        amt = rng.choice([100, 150, 200], size=size)
    else:
        raise ValueError(kind)
    t = start + np.concatenate([[0], np.cumsum(np.maximum(gaps, 1))])
    return t.astype(np.int64), np.maximum(amt, 1).astype(np.int64)


def plant(bg, kind, size, group, jitter, seed):
    """Add `group` new cards, each carrying one burst. Returns the data and the planted card ids."""
    cards, times, amounts = bg
    rng = np.random.default_rng(seed)
    first = int(cards.max()) + 1
    ids = np.arange(first, first + group)
    parts = [(np.full(size, cid), *burst(kind, size, jitter, rng)) for cid in ids]
    c = np.concatenate([cards] + [p[0] for p in parts])
    t = np.concatenate([times] + [p[1] for p in parts])
    a = np.concatenate([amounts] + [p[2] for p in parts])
    return (c, t, a), ids


def features(data, resolution=1):
    """FraudGuess Sec. 3.3 features per card: n_tx, distinct inter-arrival times, distinct amounts, median amount.

    `resolution` is the time bin in seconds used before counting distinct gaps; the paper does not state one.
    Cards with one transaction have zero gaps; we count that as 0 distinct gaps.
    """
    cards, times, amounts = data
    order = np.lexsort((times, cards))
    c, t, a = cards[order], times[order], amounts[order]
    uniq, start, n = np.unique(c, return_index=True, return_counts=True)
    feats = np.zeros((len(uniq), 4))
    feats[:, 0] = n
    for k, (s, m) in enumerate(zip(start, n)):
        tt, aa = t[s:s + m], a[s:s + m]
        feats[k, 1] = len(np.unique(np.diff(tt) // resolution)) if m > 1 else 0
        feats[k, 2] = len(np.unique(aa))
        feats[k, 3] = np.median(aa) / 100.0
    return uniq, feats


def log_features(feats):
    return np.log10(feats + 1.0)


def score_iforest(X, seed):
    from sklearn.ensemble import IsolationForest
    return -IsolationForest(n_estimators=100, random_state=seed).fit(X).score_samples(X)


def diagonal_offsets(feats):
    """The heatmap offsets an analyst reads: log n minus log distinct gaps, and minus log distinct amounts."""
    ln = np.log10(feats[:, 0] + 1.0)
    return np.column_stack([ln - np.log10(feats[:, 1] + 1.0), ln - np.log10(feats[:, 2] + 1.0)])


def score_ecod(X):
    from pyod.models.ecod import ECOD
    return ECOD().fit(X).decision_scores_


def score_region_rule(feats):
    """Automated analyst: the paper's three marked regions as one score.

    MG-t: many transactions, few distinct gaps; MG-$: many transactions, few distinct amounts;
    Small-$: many transactions, small median. Each region score is a rank-normalised margin; the card
    takes its largest region score, as an analyst marks a card that falls in any region.
    """
    n, dt, da, med = (feats[:, i] for i in range(4))
    ln = np.log10(n)
    regions = [ln - np.log10(dt + 1), ln - np.log10(da), ln - np.log10(med + 0.01)]
    ranks = [np.argsort(np.argsort(r)) / (len(r) - 1) for r in regions]
    return np.max(ranks, axis=0)


def score_mccatch(X, classes, jars, heap="8G", timeout=1800):
    """Run the authors' Java McCatch on X (log features) and return per-point scores in row order."""
    with tempfile.TemporaryDirectory() as tmp:
        path = os.path.join(tmp, "x.csv")
        np.savetxt(path, X, delimiter=",", fmt="%.10g")
        out = os.path.join(tmp, "out")
        cmd = ["java", f"-Xmx{heap}", "-cp", ":".join([classes] + list(jars)), "elki.application.KDDCLIApplication",
               "-algorithm", "outlier.distance.McCatch", "-dbc.in", path, "-mccatch.a", "15",
               "-mccatch.b", "0.1", "-mccatch.c", "0.1", "-mccatch.output", "2",
               "-resulthandler", "ResultWriter", "-out", out]
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
        if proc.returncode != 0:
            raise RuntimeError(proc.stderr[-2000:])
        scores = np.full(len(X), np.nan)
        with open(os.path.join(out, "McCatch score per point Order.txt")) as f:
            for line in f:
                if line.startswith("ID="):
                    head, val = line.rsplit("=", 1)
                    scores[int(head.split()[0][3:]) - 1] = float(val)
    if np.isnan(scores).any():
        raise RuntimeError("McCatch returned scores for fewer points than given")
    return scores


def miss_at_k(scores, is_planted, k, rng):
    """Planted cards outside the top-k alerts. Ties at the cutoff are broken at random."""
    order = np.lexsort((rng.random(len(scores)), -scores))
    top = np.zeros(len(scores), bool)
    top[order[:k]] = True
    return int((is_planted & ~top).sum()), int(is_planted.sum())


def wilson(x, n, z=1.959964):
    if n == 0:
        return (float("nan"), float("nan"))
    p = x / n
    d = 1 + z * z / n
    centre = (p + z * z / (2 * n)) / d
    half = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (max(0.0, centre - half), min(1.0, centre + half))
