"""Tests for the AMENDMENT-2 additions (src/fgsim_a2.py, scripts/run_amendment2.py)."""
import os
import sys

import numpy as np

PKG = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(PKG, "src"))
sys.path.insert(0, os.path.join(PKG, "scripts"))
import fgsim  # noqa: E402
import fgsim_a2  # noqa: E402


def test_default_mix_equals_sealed_background():
    a, ka = fgsim.background(3000, 11, return_kind=True)
    b, kb = fgsim_a2.background(3000, 11)
    assert all(np.array_equal(x, y) for x, y in zip(a, b)) and np.array_equal(ka, kb)


def test_batch_cards_have_few_distinct_gaps():
    d, k = fgsim_a2.background(3000, 12, batch=0.10)
    ids, f = fgsim.features(d)
    sel = np.isin(ids, np.flatnonzero(k == 3))
    assert sel.sum() > 200 and np.median(f[sel, 1]) <= 6 and np.median(f[sel, 0]) >= 30


def test_positive_gaps():
    rng = np.random.default_rng(1)
    for j in (0, 1, 2, 5, 10):
        t, _ = fgsim_a2.burst_positive("MG-t", 40, j, rng)
        g = np.diff(t)
        assert g.min() >= max(1, 5 - j) and g.max() <= 5 + j


def test_tie_bounds_exact():
    s = np.array([3, 3, 2, 2, 2, 1.0])
    m = np.array([0, 1, 1, 0, 1, 0], bool)
    assert fgsim_a2.miss_bounds(s, m, 3) == (1, 2)
    assert fgsim_a2.miss_bounds(s, m, 1) == (2, 3)
    assert fgsim_a2.miss_bounds(s, m, 5) == (0, 0)


def test_cohort_size():
    import run_amendment2 as r
    plan = r.cohort()
    assert len(plan) == 405 and sum(p["block"] == "rescore" for p in plan) == 90
    assert len({p["a2"] for p in plan}) == 405
