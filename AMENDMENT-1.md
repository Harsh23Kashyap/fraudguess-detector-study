# AMENDMENT-1: 10,000-resample intervals (analysis only)

Registered 2026-12-09, after the seal and before any evaluation replicate was generated or scored (the sealed run eval1 was queued behind other heavy jobs when this was written; results/extension/ did not exist).

## What changes

Nothing in the sealed files. PROTOCOL.md, scripts/run_extension.py and scripts/analyze_extension.py stay as sealed, and the sealed analysis (2,000 resamples, seed 6,000,000) remains the registered primary analysis and is reported first.

Added: scripts/analyze_boot10k.py, a supplementary analysis that reads the same progress.jsonl and recomputes the same quantities with 10,000 resamples of replicates (seed 6,100,000):

- the primary paired difference (Isolation Forest minus McCatch, top 1000, MG-t size 40, jitter 0, group 20) and its verdict under the sealed rule (margin 0.10, discordant floor 10);
- the same contrast for MG-$ and Small-$;
- the cluster bootstrap interval for every cell, scorer and budget.

It writes analysis-boot10k.json next to analysis.json and refuses to overwrite.

## Why

The study's depth rule asks for intervals from at least 10,000 resamples; the sealed plan used 2,000. Both are reported. If the two verdicts differ, the sealed 2,000-resample verdict is the registered result and the difference is stated beside it.

## What it cannot change

No replicate, seed, scorer, budget, margin or verdict rule changes. No new run directory is needed because no data is regenerated.
