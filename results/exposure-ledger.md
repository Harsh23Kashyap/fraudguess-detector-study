# Exposure ledger

Every data set or seed range touched before the seal, and why. The evaluation cohort (PROTOCOL.md) uses background seeds 2,000,000 + r, injection seeds 3,000,000 + r, detector seeds from 4,000,000, tie-break seeds from 5,000,000 and bootstrap seed 6,000,000. None of these were generated or scored before the seal.

| Date | Data or seeds | Used by | Purpose |
|---|---|---|---|
| 2026-12-09 | HTTP benchmark, first 3,000 rows | McCatch preflight | check the build runs and the output format |
| 2026-12-09 | HTTP benchmark, all 222,027 rows | scripts/run_baseline_http.py | baseline reproduction (BASELINE_FIDELITY.md); not part of the extension cohort |
| 2026-12-09 | background seed 1000, 20,000 cards | FEASIBILITY.md timings | generator and feature timing |
| 2026-12-09 | background seed 1000, injection seed 1001 (MG-t, size 40, group 20, jitter 0) | one-off timing of McCatch and the fast scorers | timing and a first look at miss counts |
| 2026-12-09 | background seed 1000, injection seeds 1000 + 1000 c + 100 g + r | scripts/dev_check.py (results/dev/) | discriminating-power check |
| 2026-12-09 | background seed 1000 with 2,000 cards, injection seed 1500, detector seeds 1600+, tie seeds 1700+ | runner smoke test in private/build/smoke | check run_one end to end |
| 2026-12-09 | seeds 0 to 5 with 200 to 300 cards | tests/ | unit tests |
| 2026-12-09 | background seed 1000, injection seeds 1100 to 1104, detector seeds 1100 to 1104, tie seed 8 | scripts/dev_probe.py (results/dev/probe1/) | discriminating-power probe; scripts/dev_check.py was stopped while queued and never wrote results |
