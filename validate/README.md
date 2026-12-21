# validate

A second implementation, written from `PROTOCOL.md`, `AMENDMENT-1.md` and the raw run files. It imports json, gzip, hashlib, math, random and numpy only, never the study code.

- `validate_extension.py <run> <record>`: recomputes every miss count, rate, Wilson interval and its own 10,000-resample bootstrap from `progress.jsonl`, checks hashes and receipts, and runs 12 planted corruptions that must each be rejected; writes `results/<record>-validation.json`.
- `compare_rerun.py <original> <rerun>`: exact comparison of miss counts, compositions, ranks and McCatch score hashes between two runs; writes `results/rerun.json`.

Both refuse to overwrite their output file.

For AMENDMENT-2 (same rules, numpy only):

- `validate_amendment2.py <run> <out>`: rebuilds the 405-replicate cohort from the amendment text, checks the seal, run hashes and receipts, recomputes McCatch ranks, distinct scores and exact tie bounds from the stored score vectors, every rate, Wilson interval, paired difference, verdict and flip rule, and the re-scoring identities with eval1; runs 16 planted corruptions (reorder, score change, membership change, label flip, hash, seal, interval) that must each be rejected. Record: `results/amendment2-validation.json`.
- `compare_rerun_a2.py <first> <rerun> <out>`: exact field-by-field comparison of two AMENDMENT-2 runs (timings excluded); record `results/amendment2-rerun.json`.
