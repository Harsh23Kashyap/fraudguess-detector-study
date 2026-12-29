# Tests

The full suite covers feature extraction, burst shapes, seeded simulation, tie-breaking, Wilson intervals, cohort construction, verdict rules and runner refusal conditions. After setting up `environment/`, run from the repository root with the bundled receipt helper:

```sh
PYTHONPATH=vendor environment/.venv/bin/python -m pytest tests -q
```

The suite includes synthetic data generation and bootstrap calls. For the latest publication review, only these ten deterministic tests were run, without a new simulator, detector or resampling run:

```sh
PYTHONPATH=vendor environment/.venv/bin/python -m pytest -q -p no:cacheprovider \
  tests/test_fgsim.py::test_features_on_hand_example \
  tests/test_fgsim.py::test_features_sorts_by_time_within_card \
  tests/test_fgsim.py::test_resolution_merges_gaps \
  tests/test_runners.py::test_plan_counts_and_seeds_disjoint_from_development \
  tests/test_runners.py::test_runner_refuses_without_seal \
  tests/test_runners.py::test_runner_refuses_broken_seal \
  tests/test_runners.py::test_runner_refuses_to_overwrite \
  tests/test_runners.py::test_analysis_verdicts \
  tests/test_a2.py::test_tie_bounds_exact \
  tests/test_a2.py::test_cohort_size
```

Those ten pass in the publication reviewer’s existing Python environment. They do not verify the frozen dependency environment, external Java build, whole test suite or original experiment.
