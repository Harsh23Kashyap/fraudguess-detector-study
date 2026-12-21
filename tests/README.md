# tests

`pytest` tests for the features (against hand-computed examples), burst shapes, seeding, miss counting with ties, the Wilson interval, and the runners' refusal on a missing or broken seal and on an existing run folder. `test_a2.py` covers the AMENDMENT-2 additions: the default mix equals the sealed background, batch cards have few distinct gaps, gaps stay positive, tie bounds are exact, and the run plan has 405 replicates, 90 of them the eval1 re-scoring. Run with `environment/.venv/bin/python -m pytest tests -q`.
