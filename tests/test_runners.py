import importlib.util
import json
import os
import sys

import numpy as np
import pytest

PKG = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def load(name):
    spec = importlib.util.spec_from_file_location(name, os.path.join(PKG, "scripts", f"{name}.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_plan_counts_and_seeds_disjoint_from_development():
    ext = load("run_extension")
    plan = ext.replicate_plan()
    assert len(plan) == 9 * 15 + 30 + 30 + 15 + 15 + 15
    assert [p["replicate"] for p in plan] == list(range(len(plan)))
    # development used background seed 1000 and injection seeds below 1_000_000
    assert ext.BG_SEED > 1_000_000 and ext.PLANT_SEED > 1_000_000


def test_runner_refuses_without_seal(tmp_path, monkeypatch):
    ext = load("run_extension")
    monkeypatch.setattr(ext, "PKG", str(tmp_path))
    monkeypatch.setattr(sys, "argv", ["run_extension.py", "x"])
    with pytest.raises(SystemExit, match="no seal"):
        ext.main()


def test_runner_refuses_broken_seal(tmp_path, monkeypatch):
    ext = load("run_extension")
    (tmp_path / "results").mkdir()
    (tmp_path / "a.txt").write_text("one")
    (tmp_path / "results" / "freeze.json").write_text(json.dumps({"files": {"a.txt": "0" * 64}}))
    monkeypatch.setattr(ext, "PKG", str(tmp_path))
    monkeypatch.setattr(sys, "argv", ["run_extension.py", "x"])
    with pytest.raises(SystemExit, match="seal broken"):
        ext.main()


def test_runner_refuses_to_overwrite(tmp_path, monkeypatch):
    ext = load("run_extension")
    (tmp_path / "results" / "extension" / "x").mkdir(parents=True)
    (tmp_path / "a.txt").write_text("one")
    import hashlib
    digest = hashlib.sha256(b"one").hexdigest()
    (tmp_path / "results" / "freeze.json").write_text(json.dumps({"files": {"a.txt": digest}}))
    monkeypatch.setattr(ext, "PKG", str(tmp_path))
    monkeypatch.setattr(sys, "argv", ["run_extension.py", "x"])
    with pytest.raises(SystemExit, match="refusing to overwrite"):
        ext.main()


def test_analysis_verdicts():
    an = load("analyze_extension")
    assert an.verdict([0.5, 0.9], 50).startswith("iforest misses more")
    assert an.verdict([-0.05, 0.05], 0).startswith("tie")
    assert an.verdict([0.5, 0.9], 3).startswith("inconclusive")
    assert an.verdict([-0.2, 0.3], 50) == "inconclusive"


def test_cluster_boot_brackets_rate():
    an = load("analyze_extension")
    rng = np.random.default_rng(0)
    lo, hi = an.cluster_boot([10, 0, 20, 5], [20, 20, 20, 20], rng)
    assert lo <= 35 / 80 <= hi
