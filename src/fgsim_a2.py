"""AMENDMENT-2 additions to fgsim: a background with adjustable honest look-alike shares, an honest
MG-t look-alike kind, MG-t bursts with positive gaps only, a per-pair Isolation Forest, and tie-aware
miss counting at any budget. fgsim.py itself is sealed and unchanged.
"""
import numpy as np

import fgsim

DAY = fgsim.DAY
WINDOW_DAYS = fgsim.WINDOW_DAYS


def background(n_cards, seed, recurring=0.10, small=0.05, batch=0.0):
    """Honest cards over 30 days with kinds 0 ordinary, 1 recurring, 2 small-amount, 3 batch.

    Kinds 0 to 2 follow fgsim.background draw for draw, so recurring=0.10, small=0.05, batch=0 returns
    exactly fgsim.background(n_cards, seed). Kind 3 (batch, the honest MG-t look-alike, our assumption):
    an automated payer whose transactions come in 1 to 3 sessions; inside a session the gap is one
    card-specific period of 5 to 600 s plus uniform integer jitter in [-1, 1]; amounts vary as for an
    ordinary card. It has many transactions and few distinct gaps, like MG-t, but more than one gap value.
    """
    rng = np.random.default_rng(seed)
    ordinary = 1.0 - recurring - small - batch
    if ordinary < 0:
        raise ValueError("shares exceed 1")
    if batch > 0:
        kind = rng.choice(4, size=n_cards, p=[ordinary, recurring, small, batch])
    else:
        kind = rng.choice(3, size=n_cards, p=[ordinary, recurring, small])
    n_tx = rng.negative_binomial(2, 2 / (2 + 25), size=n_cards) + 1
    n_tx[kind == 2] = rng.negative_binomial(3, 3 / (3 + 60), size=(kind == 2).sum()) + 5
    if (kind == 3).any():
        n_tx[kind == 3] = rng.negative_binomial(3, 3 / (3 + 40), size=(kind == 3).sum()) + 10
    cards, times, amounts = [], [], []
    for c in range(n_cards):
        m = int(n_tx[c])
        if kind[c] == 3:
            t, amt = _batch_card(m, rng)
        else:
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
    return (np.concatenate(cards), np.concatenate(times), np.concatenate(amounts)), kind


def _batch_card(m, rng):
    period = int(rng.integers(5, 601))
    sessions = int(rng.integers(1, 4))
    sizes = rng.multinomial(m, np.full(sessions, 1.0 / sessions))
    parts = []
    for s in sizes:
        if s == 0:
            continue
        start = int(rng.integers(0, WINDOW_DAYS - 1)) * DAY + int(rng.integers(6 * 3600, 22 * 3600))
        gaps = np.maximum(period + rng.integers(-1, 2, size=s - 1), 1)
        parts.append(start + np.concatenate([[0], np.cumsum(gaps)]))
    t = np.concatenate(parts).astype(np.int64)
    amt = np.round(np.exp(rng.normal(np.log(rng.uniform(8, 80)), 1.0, size=m)) * 100)
    return t, amt


def burst_positive(kind, size, jitter, rng):
    """fgsim.burst with MG-t and Small-$ gaps drawn uniformly from the positive part of [base - j, base + j].

    The sealed fgsim.burst clips nonpositive gaps to 1 s, which piles gaps at 1 s when j >= 5 for MG-t.
    Here gaps are uniform on {max(1, base - j), ..., base + j}: no pile, every gap at least 1 s.
    MG-$ is unchanged from fgsim.burst.
    """
    if kind == "MG-$":
        return fgsim.burst(kind, size, jitter, rng)
    start = int(rng.integers(0, (WINDOW_DAYS - 1) * DAY))
    base = 5 if kind == "MG-t" else 15
    gaps = rng.integers(max(1, base - jitter), base + jitter + 1, size=size - 1)
    if kind == "MG-t":
        amt = np.round(np.exp(rng.normal(np.log(40), 1.0, size=size)) * 100)
    elif kind == "Small-$":
        amt = rng.choice([100, 150, 200], size=size)
    else:
        raise ValueError(kind)
    t = start + np.concatenate([[0], np.cumsum(gaps)])
    return t.astype(np.int64), np.maximum(amt, 1).astype(np.int64)


def plant_positive(bg, kind, size, group, jitter, seed):
    cards, times, amounts = bg
    rng = np.random.default_rng(seed)
    first = int(cards.max()) + 1
    ids = np.arange(first, first + group)
    parts = [(np.full(size, cid), *burst_positive(kind, size, jitter, rng)) for cid in ids]
    c = np.concatenate([cards] + [p[0] for p in parts])
    t = np.concatenate([times] + [p[1] for p in parts])
    a = np.concatenate([amounts] + [p[2] for p in parts])
    return (c, t, a), ids


def score_iforest_pairs(X, seed):
    """Isolation Forest on each 2D log-log feature pair (the paper's heatmaps, i < j), rank-normalised,
    and a card takes its largest pair score: the analyst marks a card that is outlying on any heatmap."""
    n = len(X)
    best = np.zeros(n)
    for i in range(X.shape[1]):
        for j in range(i + 1, X.shape[1]):
            s = fgsim.score_iforest(X[:, [i, j]], seed)
            best = np.maximum(best, np.argsort(np.argsort(s, kind="stable"), kind="stable") / (n - 1))
    return best


def tie_ranks(scores, is_planted):
    """For each planted card: how many cards score strictly higher, and how many score at least as high."""
    s = np.sort(scores)
    p = scores[is_planted]
    greater = len(s) - np.searchsorted(s, p, side="right")
    geq = len(s) - np.searchsorted(s, p, side="left")
    return greater.astype(int), geq.astype(int)


def miss_bounds(scores, is_planted, k):
    """Fewest and most planted cards outside the top k over every possible tie-break at the cutoff:
    planted cards placed first among equal scores, then last."""
    out = []
    for key in (~is_planted, is_planted):
        order = np.lexsort((key, -scores))
        top = np.zeros(len(scores), bool)
        top[order[:k]] = True
        out.append(int((is_planted & ~top).sum()))
    return out[0], out[1]


def miss_draws(scores, is_planted, k, rng, draws):
    """Misses at k under `draws` independent seeded tie-breaks."""
    return [fgsim.miss_at_k(scores, is_planted, k, rng)[0] for _ in range(draws)]
