# PROTOCOL: how many planted lockstep cards do the detectors FraudGuess plans to use miss?

## Status at registration

UNRUN; locally frozen. Registered 2026-12-09 before any evaluation seed was generated or scored. The development probe (results/dev/probe1/, 5 replicates, plus one timing replicate) and the HTTP baseline (BASELINE_FIDELITY.md, within tolerance: AUROC 0.95978, a 29-member all-attack microcluster) ran before the seal; results/exposure-ledger.md lists everything touched.

Design change before the seal: the draft primary pooled MG-t, MG-$ and Small-$. On the development probe the two detectors fail on different shapes (top-1000 misses, Isolation Forest vs McCatch: MG-t 20/20 vs 0/20, MG-$ 0/20 vs 20/20, Small-$ 0/20 vs 0/20), so a pooled difference would be near zero and hide both failures. The primary is now MG-t only, with MG-$ as a registered two-sided secondary contrast, and the MG-t primary cell has 30 replicates instead of 15. The planned 72-replicate development check (scripts/dev_check.py) waited 60 minutes for a heavy slot and was stopped unrun; the 5-replicate probe ran instead (about 3 minutes of CPU).

## Question

FraudGuess (arXiv 2509.15493v2, Sec. 3.3) marks suspicious cards on its feature heatmaps by hand and plans to hand that step to outlier detectors "like Isolation Forest, Gen2Out, etc.". On the paper's four per-card features, what share of planted lockstep cards (its MG-t, MG-$ and Small-$ shapes) does each candidate detector leave outside the top 100 and top 1000 alerts, the budgets of the paper's Table 2?

## Hypothesis

H1 (primary): at the top-1000 budget, Isolation Forest on the four log features misses a larger share of planted MG-t cards (size 40, jitter 0, group 20) than McCatch on the same features, by more than 0.10.

H2 (registered secondary, two-sided): for MG-$ cards of the same size and group, McCatch misses more than Isolation Forest (development probe: 20/20 vs 0/20).

Mechanism: honest cards lie along the diagonal of the heatmaps (distinct gaps and distinct amounts grow with the number of transactions). A lockstep card is extreme only jointly (many transactions and few distinct values), not on any single axis, and many honest cards share each marginal value (cards with one or two transactions have zero or one gap). Isolation Forest isolates with axis-parallel cuts, so it ranks marginal extremes first; McCatch measures distance to the nearest inliers and groups identical cards into a microcluster.

Outcomes that can be told apart (secondary contrasts, same cohort):
- Axis-parallel mechanism: Isolation Forest's miss rate stays high at group size 1, and falls when the two diagonal offsets an analyst reads (log n minus log distinct gaps, log n minus log distinct amounts) are added as features (iforest_diag).
- Masking mechanism: the miss rate rises with group size (1, 5, 20, 50) and is low at group size 1.
- Neither: Isolation Forest catches the planted cards (H1 false).

## Data

- Synthetic transactions from src/fgsim.py `background`: 20,000 honest cards over 30 days, integer seconds and integer cents. Card mix: 85% ordinary (negative binomial count, mean about 26 transactions, lognormal amounts around a card-specific median of $8 to $80), 10% recurring (60% of payments repeat one to three fixed amounts), 5% busy small-amount cards (80% one fixed fare of $1.50 to $3.50). The recurring and small-amount cards are honest look-alikes of MG-$ and Small-$. These are our assumptions, not the institution's data.
- Planted cards (`plant`, `burst`): each planted card is a new card whose whole history in the window is one burst. MG-t: gaps of 5 s plus uniform integer jitter in [-j, j], varied amounts. MG-$: every amount $0.99, gaps of 60 s to 1 h. Small-$: amounts from {$1, $1.50, $2}, gaps of 15 s plus jitter. The 5 s, $0.99, small round amounts and 15 s come from the paper's examples (Sec. 3.3, cards '93522' and '6269035').
- Features (`features`): number of transactions, distinct inter-arrival times at 1 s resolution, distinct amounts, median amount (Sec. 3.3). Detectors see log10(x + 1) of the four.

## Evaluation cohort

Fixed now, in scripts/run_extension.py `CELLS`. One replicate is one fresh background (seed 2,000,000 + r) plus one planted cell (seed 3,000,000 + r).

- Types block: MG-t and Small-$ at size 10 and 40 by jitter 0 and 10 s, MG-$ at size 10 and 40, all with group size 20; 15 replicates per cell except the MG-t size 40 jitter 0 cell (primary), which has 30 (10 cells, 165 replicates, 3,300 planted cards).
- Group block: MG-t, size 40, jitter 0, group size 1 (30 replicates), 5 and 50 (15 each). Group size 20 is the types-block cell.
- Null block: 15 backgrounds with nothing planted.
- Total 240 replicates. Development used background seed 1000 and injection seeds under 1,000,000 only.

## Methods

Scorers, all on the same features of the same replicate:
- iforest: scikit-learn 1.6.1 IsolationForest, 100 trees, default subsample 256, five seeds per replicate (4,000,000 + 10 r + s); per-card misses averaged over the five.
- ecod: PyOD 2.0.5 ECOD, defaults.
- mccatch: the authors' Java McCatch (commit cdc4207c, a = 15, b = 0.1, c = 0.1), built against ELKI 0.8.0; per-point scores.
- region_rule: the automated analyst. For each of the paper's three regions, a margin (log n minus log of distinct gaps + 1, of distinct amounts, of median + 0.01) is rank-normalised; a card takes its largest region score.
- iforest_diag: Isolation Forest as above on the four log features plus the two diagonal offsets (mechanism test).
- region_rule_res10: the region rule with gaps counted in 10 s bins (resolution sensitivity), MG-t and Small-$ replicates only.

A planted card is missed at budget k if it is outside the k highest scores; ties at the cutoff are broken by a seeded random draw (5,000,000 + r).

## Control

McCatch is the primary comparator: the strongest equally informed detector, from the same group, built for microclusters, and the one FraudGuess's Sec. 2 lists among group-anomaly methods. The region rule is the equally informed analyst-style control: it knows the three regions and nothing else.

## Primary endpoint

Difference in miss rate at the top-1000 budget, Isolation Forest minus McCatch, for the types-block MG-t cell with size 40, jitter 0 and group size 20 (30 replicates, 600 planted cards). Numerical target: the 95% cluster bootstrap interval of the difference lies above 0.10.

## Analysis plan

- Independent unit: the replicate (a fresh background and its planted group). Cards within a replicate are clustered.
- Per cell and scorer: miss rate = misses / planted cards; Wilson 95% interval on card counts (ignores clustering, reported for reference) and a cluster bootstrap percentile interval (2,000 resamples of replicates, seed 6,000,000).
- Primary: paired cluster bootstrap of the difference (same replicates for both scorers), 2,000 resamples.
- Equivalence margin for a tie: 0.10 absolute. Tie if the interval lies inside (-0.10, 0.10).
- Discordant floor: at least 10 replicate-seed pairs where Isolation Forest's and McCatch's miss counts differ; fewer is inconclusive unless the result is a tie.
- Minimum detectable effect: miss outcomes were all-or-none within a replicate on the development probe, so the effective sample is the 30 replicates; a paired difference of about 0.25 is detectable at 80% power. The development probe showed 1.0 on one MG-t replicate, so the design can resolve an effect of that size; it cannot resolve differences under about 0.25.
- Inconclusive: the interval covers 0.10 or -0.10 and is not inside the margin, or the discordant floor is not met.
- Seeds: listed above; Isolation Forest uses five seeds per replicate, more than the one-seed minimum.
- Analysis code: scripts/analyze_extension.py, sealed with this file.

## Secondary measures

- Every cell and scorer at top 100 and top 1000, with both intervals.
- H2: the same paired difference and verdict rule for MG-$ (15 replicates), and for Small-$ (15 replicates, development probe 0/20 vs 0/20, so a tie is expected).
- Group-size curve for Isolation Forest and McCatch (1, 5, 20, 50). Development probe at group size 1: Isolation Forest missed 2 of 2 single MG-t cards, McCatch 0 of 2, which points to the axis-parallel mechanism rather than masking.
- Jitter effect (0 vs 10 s) for MG-t and Small-$, and the 10 s resolution rule on the same replicates.
- iforest_diag minus iforest (mechanism test).
- Null block: honest card kinds (ordinary, recurring, small-amount) among each scorer's top 100, a measure of what each scorer flags when nothing is planted.
- Best rank of any planted card per replicate; number of distinct McCatch scores (ties).

## Costs

Development timing on a shared machine (load average 160 to 230): background and features about 4 s, the fast scorers 1 to 25 s, McCatch 7 to 37 s per replicate at 20,000 cards. 240 replicates on 4 workers: about 30 to 60 minutes through `prt heavy`; about 5 GB peak memory; outputs under 50 MB.

## Rerun tolerance

The generator, injection, Isolation Forest, ECOD, tie-breaks and bootstrap are seeded, and McCatch is deterministic, so a clean rerun must reproduce every miss count exactly. Any difference in a miss count is a discrepancy to explain; bootstrap intervals must match to 1e-9.

## Failure handling

- A McCatch failure keeps its receipt (status "error") and stops the run; the failed run directory is kept, the cause goes in AMENDMENT-1.md, and a new run directory is used.
- If McCatch fails the HTTP fidelity tolerance, McCatch results are reported as "unverified build" next to every number.
- No replicate is dropped or rerun on its own. Partial runs are reported as partial.

## Validation scope

- Validated: the four features against hand-computed examples, burst shapes, seeding, miss counting with ties, Wilson interval, runner refusal on a missing or broken seal and on an existing run directory (tests/).
- Not validated: realism of the synthetic background against real card data (none is available); McCatch beyond the HTTP check; Gen2Out.

## Unrun

- The 72-replicate development check: `cd toolkit && python3 -m prt heavy -- <pkg>/environment/.venv/bin/python <pkg>/scripts/dev_check.py dev1` (stopped while queued; development seeds only, so it may still be run after the seal for the record, but it cannot change this design).
- Everything in this protocol. Command: `cd toolkit && python3 -m prt heavy -- <pkg>/environment/.venv/bin/python <pkg>/scripts/run_extension.py eval1 --workers 4`, then `<pkg>/environment/.venv/bin/python <pkg>/scripts/analyze_extension.py eval1`.
- Gen2Out (no licence file; 18 minutes on HTTP in McCatch Table VI). Adding it needs AMENDMENT-1.md and a subsampled run; not part of the sealed design.
- Bursts planted inside existing honest card histories (IDEAS.md candidate 4) and the feature ablation (candidate 5).
