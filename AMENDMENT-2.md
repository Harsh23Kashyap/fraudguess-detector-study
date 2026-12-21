# AMENDMENT-2: look-alike share, positive-gap jitter and budget-fraction sweep (new run)

## Status at registration

UNRUN; locally hash-sealed in results/freeze-amendment2.json on 2026-12-15 before any evaluation replicate of this amendment was generated. PROTOCOL.md, AMENDMENT-1.md and every file in results/freeze.json stay unchanged; eval1 and eval2 stay the registered results of PROTOCOL.md.

Seen before the seal: eval1 and eval2 in full (PROTOCOL.md results), the panel review, and one development smoke run of 2 sweep replicates on development seeds (private/scratch/a2-dev/smoke1, background seed 500,000, MG-t size 40, group 20, jitter 0). In it McCatch missed a mean of 2.5 of 20 planted cards at the 1% budget with no MG-t look-alikes and 20 of 20 with 10% look-alikes; Isolation Forest missed 20 of 20 in both. One replicate per level, so this is a pointer, not a result, and it is disclosed because it was seen before the seal.

## Why

The panel found that the honest mix has look-alikes for MG-$ (10% recurring cards) and Small-$ (5% small-amount cards) but none for MG-t, the one shape McCatch wins; that the jitter cell clips nonpositive gaps to 1 s (fgsim.burst uses max(gap, 1), so jitter 10 s on a 5 s gap puts 7 of 21 draws at 1 s); that top 100 and top 1000 of 20,020 cards are 0.5% and 5% of the cohort, not the paper's operating point on million-scale data; and that McCatch's tied scores at the cutoff were not reported.

## Question

On the same simulator, where does the winner between Isolation Forest and McCatch change as the share of honest look-alikes of each planted shape grows, as positive-gap jitter grows, and as the alert budget shrinks from 5% to 0.1% of the cohort?

## Data

- New honest kind 3, batch (our assumption, the MG-t look-alike): an automated payer with 10 + NB(3, mean 40) transactions in 1 to 3 sessions; inside a session every gap is one card-specific period drawn from 5 to 600 s plus uniform integer jitter in [-1, 1]; amounts vary as for an ordinary card. src/fgsim_a2.py `background`; with batch share 0 and the PROTOCOL.md shares it returns fgsim.background exactly (tests/test_a2.py).
- Positive-gap jitter: MG-t gaps uniform on {max(1, 5 - j), ..., 5 + j}, no clipping (`burst_positive`). For j up to 4 this is the sealed distribution.
- Planted cards: size 40, group 20, new cards, as in PROTOCOL.md.

## Evaluation cohort

Fixed in scripts/run_amendment2.py `SWEEP` and `RESCORE`; 405 replicates.

- Sweep, 15 replicates per cell, 21 cells (315 replicates). Look-alike axis for each shape at jitter 0: MG-t with batch share 0, 1, 2, 5, 10% (recurring 10%, small 5%); MG-$ with recurring share 0, 5, 10, 20% (small 5%, batch 0); Small-$ with small share 0, 2.5, 5, 10% (recurring 10%, batch 0). Jitter axis for MG-t: 1, 2, 5, 10 s at batch share 0 and at 5%; jitter 0 is the look-alike axis cell with the same mix. Seeds: background 7,000,000 + i, injection 8,000,000 + i, Isolation Forest 9,000,000 + 10 i + s (s = 0 to 4), tie draws 10,000,000 + replicate id, where i = 0 to 14 is the replicate index in its cell. The same i gives the same background in every cell with the same mix, so jitter contrasts are paired on the same 15 backgrounds.
- Re-scoring of eval1 on its own seeds (90 replicates): the primary cell (30), MG-$ size 40 (15), Small-$ size 40 jitter 0 (15), MG-t size 40 jitter 10 (15, sealed clipping), and the same 15 backgrounds and injection seeds with MG-t jitter 0. The first four must reproduce eval1: every McCatch score hash equal to its eval1 receipt and every sealed miss field equal to eval1 progress.jsonl.

## Methods

- Scorers on the sweep: Isolation Forest (5 seeds), iforest_pairs (Isolation Forest on each of the six 2D log-log feature pairs that FraudGuess draws as heatmaps, rank-normalised, a card takes its largest pair score; 5 seeds), ECOD, region rule, McCatch (unchanged build and parameters). Re-scoring uses the sealed scorers of eval1.
- Budgets: 0.1, 0.25, 0.5, 1, 2 and 5% of the cards in the replicate (20, 50, 100, 200, 400 and 1,001 of 20,020), plus the fixed 100 and 1000.
- Ties: for every scorer run and budget, the exact fewest and most misses over all tie-breaks at the cutoff, and the mean over 20 seeded tie-break draws. McCatch's score vector is stored per replicate (scores/), with one gzip receipt per McCatch call.

## Primary endpoint

The flip-point rule for MG-t: along the batch share (0, 1, 2, 5, 10%), at the 1% budget (200 of 20,020 cards), the verdict of the paired difference Isolation Forest minus McCatch, and the first adjacent pair of shares where the verdict changes. It is reported whatever it shows, including no flip. No numerical target.

## Analysis plan

- Unit: the replicate; cluster bootstrap over replicates, 10,000 resamples, seed 11,000,000 (resampling streams, not seeds of the experiment).
- Verdict per cell and budget: the PROTOCOL.md rule (margin 0.10, at least 10 differing replicate-seed pairs, else inconclusive); verdict labels "iforest misses more", "mccatch misses more", "tie", "inconclusive". Replicate-seed pairs are not independent units; the floor only guards against a degenerate contrast.
- Miss rate per cell, scorer and budget with Wilson (on rounded counts, reference only), cluster interval and tie bounds.
- Secondary: flip rules for MG-$ along recurring share and Small-$ along small share at every budget; the MG-t flip rule at every other budget; paired jitter contrasts (j minus 0 on the same backgrounds) for McCatch, Isolation Forest and the region rule at batch 0 and 5%; for the re-scored eval1 cells, percentile budgets, tie bounds, McCatch distinct scores and best ranks, and the jitter 10 minus jitter 0 contrast on the same 15 replicates; honest kinds among the top 0.1%, 1% and top 1000.
- Code: scripts/analyze_amendment2.py, sealed with this file.

## Costs

Development smoke: about 26 s per replicate on one worker (22 s fast scorers, 4 s McCatch), peak resident 0.61 GB per process. 405 replicates on 6 workers: about 30 to 40 minutes; declared peak PRT_HEAVY_GB=8 (6 workers, each a Python process and a McCatch JVM). Outputs about 50 MB.

## Rerun tolerance

Every stochastic step is seeded and McCatch is deterministic, so a clean rerun must reproduce every miss count, tie bound, tie-draw mean and McCatch score hash exactly.

## Failure handling

A McCatch failure keeps its receipt and stops the run. The runner is resumable (--resume skips replicates already in progress.jsonl and keeps earlier receipts as attempt files). No replicate is dropped or rerun on its own; a partial run is reported as partial.

## Validation scope

Validated by tests/test_a2.py: the default-mix equality with fgsim.background, batch cards with few distinct gaps, positive gaps, exact tie bounds, cohort size. Not validated: realism of the batch kind or of any honest kind against real card data.

## Unrun

- Command: `cd toolkit && PRT_HEAVY_GB=8 python3 -m prt heavy -- <pkg>/environment/.venv/bin/python <pkg>/scripts/run_amendment2.py a2run1 --workers 6`, then `<pkg>/environment/.venv/bin/python <pkg>/scripts/analyze_amendment2.py a2run1`.
- Not in this amendment: MG-t bursts embedded in existing honest histories, Extended Isolation Forest, Gen2Out.
