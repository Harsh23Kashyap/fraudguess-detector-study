# scripts

Historical runners and analyses for the study. `run_extension.py` checks `results/freeze.json`; `run_amendment2.py` checks both seals and supports resuming a run. `run_baseline_http.py` refuses an existing output folder but does not check a protocol seal.

These scripts expect the original shared folder layout and unshipped detector inputs. From a standalone checkout, use `PYTHONPATH=vendor` for the bundled hash/receipt helper. The full `prt` CLI and heavy-job scheduler are not included. See `environment/README.md` before running anything; analysis scripts can perform bootstrap resampling and are not website-build steps.

- `run_baseline_http.py <run>`: the authors' McCatch on the released HTTP file (needs the McCatch build described in `environment/README.md`); writes `results/baseline/<run>/`.
- `run_extension.py <run> --workers 4`: the sealed planted-burst study, 240 replicates; writes `results/extension/<run>/`.
- `analyze_extension.py <run>`: the sealed analysis (miss rates, Wilson intervals, 2,000-resample cluster bootstrap); writes `analysis.json`.
- `analyze_boot10k.py <run>`: the 10,000-resample supplement from `AMENDMENT-1.md`.
- `rerun_clean.sh <run>`: fresh environment and McCatch build, then the runner and both analyses.
- `dev_probe.py`, `dev_check.py`: development runs from before the seal (probe kept as evidence; the check is unrun).

For AMENDMENT-2 (sealed in `results/freeze-amendment2.json`; the runner checks both seals):

- `run_amendment2.py <run> --workers 6 [--resume]`: the look-alike, jitter and budget sweep plus the eval1 re-scoring, 405 replicates; resumable; writes `results/amendment2/<run>/` with every McCatch score vector in `scores/`.
- `analyze_amendment2.py <run>`: rates and tie bounds at every budget, cluster bootstrap intervals, paired contrasts, verdicts and flip rules; writes `analysis.json`.
- `rerun_clean_a2.sh <run>`: fresh venv in `private/build/` (removed at the end), caches off, McCatch rebuilt and byte-compared, then the runner and the analysis.
- `reanalyze_ruling1.py`: declared post hoc, not sealed; budget fractions, tie measures and the jitter cell's cluster interval from stored eval1 fields; writes `results/ruling1-reanalysis.json`.
