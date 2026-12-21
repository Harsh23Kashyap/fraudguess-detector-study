import os
import sys

import numpy as np
import pytest

PKG = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(PKG, "src"))
import fgsim  # noqa: E402


def test_features_on_hand_example():
    # card 0: gaps 5, 5, 7 -> 2 distinct; amounts 99, 99, 150, 99 -> 2 distinct; median 0.99
    cards = np.array([0, 0, 0, 0, 1])
    times = np.array([0, 5, 10, 17, 3])
    amts = np.array([99, 99, 150, 99, 1000])
    ids, f = fgsim.features((cards, times, amts))
    assert list(ids) == [0, 1]
    assert f[0].tolist() == [4, 2, 2, 0.99]
    assert f[1].tolist() == [1, 0, 1, 10.0]


def test_features_sorts_by_time_within_card():
    cards = np.array([0, 0, 0])
    times = np.array([20, 0, 10])
    ids, f = fgsim.features((cards, times, np.array([1, 2, 3])))
    assert f[0, 1] == 1


def test_resolution_merges_gaps():
    cards = np.zeros(4, int)
    times = np.array([0, 5, 11, 18])
    _, f1 = fgsim.features((cards, times, np.ones(4, int)), resolution=1)
    _, f10 = fgsim.features((cards, times, np.ones(4, int)), resolution=10)
    assert f1[0, 1] == 3 and f10[0, 1] == 1


def test_mgt_without_jitter_has_one_gap():
    t, a = fgsim.burst("MG-t", 40, 0, np.random.default_rng(0))
    assert len(np.unique(np.diff(t))) == 1 and np.diff(t)[0] == 5


def test_mgt_jitter_adds_distinct_gaps():
    t, _ = fgsim.burst("MG-t", 40, 10, np.random.default_rng(0))
    assert len(np.unique(np.diff(t))) > 5


def test_mg_dollar_and_small_dollar_amounts():
    _, a = fgsim.burst("MG-$", 30, 0, np.random.default_rng(1))
    assert set(a.tolist()) == {99}
    _, a = fgsim.burst("Small-$", 30, 0, np.random.default_rng(1))
    assert set(a.tolist()) <= {100, 150, 200}


def test_plant_adds_new_cards_only():
    bg = fgsim.background(200, seed=3)
    data, ids = fgsim.plant(bg, "MG-t", 10, 4, 0, seed=4)
    assert len(ids) == 4 and ids.min() > bg[0].max()
    assert len(data[0]) == len(bg[0]) + 40


def test_background_is_seeded():
    a, b = fgsim.background(300, seed=5), fgsim.background(300, seed=5)
    assert all(np.array_equal(x, y) for x, y in zip(a, b))


def test_miss_at_k_counts_planted_outside_top():
    scores = np.array([5.0, 4.0, 3.0, 2.0, 1.0])
    planted = np.array([True, False, False, True, False])
    assert fgsim.miss_at_k(scores, planted, 2, np.random.default_rng(0)) == (1, 2)


def test_miss_at_k_breaks_ties_at_random():
    scores = np.ones(10)
    planted = np.zeros(10, bool)
    planted[0] = True
    misses = [fgsim.miss_at_k(scores, planted, 5, np.random.default_rng(s))[0] for s in range(200)]
    assert 0.3 < np.mean(misses) < 0.7


def test_wilson_known_value():
    lo, hi = fgsim.wilson(5, 10)
    assert lo == pytest.approx(0.2366, abs=1e-3) and hi == pytest.approx(0.7634, abs=1e-3)


def test_region_rule_ranks_mgt_corner_first():
    feats = np.array([[100, 1, 50, 20.0], [100, 99, 90, 20.0], [5, 4, 5, 20.0]])
    s = fgsim.score_region_rule(feats)
    assert s[0] == s.max()
