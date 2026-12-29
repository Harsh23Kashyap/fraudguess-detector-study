# Planted fraud bursts in FraudGuess’s feature space

[Open the website](https://harsh-fraudguess-detector-study.dhruv249983.chatgpt.site) · [Browse the source](https://github.com/Harsh23Kashyap/fraudguess-detector-study)

**Project guide:** [Results and limitations](FINDINGS.md) · [Study plan](PROTOCOL.md) · [Website setup](website/README.md) · [Release notes](SOURCE_RELEASE_NOTES.md)

FraudGuess (Cordeiro, Lee, Faloutsos, arXiv 2509.15493v2) finds new fraud types by plotting four per-card features as heatmaps; an analyst marks the suspicious cards by hand. Its Sec. 3.3 says the authors plan to hand that marking step to outlier detectors "like Isolation Forest, Gen2Out, etc."; a human still labels the marked groups (Algorithm 1, line 6). FraudGuess releases no code or data. This study rebuilds the four features on simulated transactions, plants the paper's three burst shapes (MG-t, MG-$, Small-$) and counts how many planted cards each detector leaves outside its alert budget, with and without honest cards that look like the bursts.

## Question

If the marking step is automated, how many planted fraud cards does each candidate detector miss, on which burst shapes, and how many honest look-alike cards does it take to change the answer?

## Finding

Budgets are fractions of a 20,020-card cohort (20,000 honest cards plus 20 planted). The fixed budgets of 100 and 1000 alerts are 0.50% and 4.995% of it.

The flip-point rule (AMENDMENT-2, 1% budget = 200 of 20,020 cards, MG-t cards with 40 transactions and 5 s gaps in groups of 20, 15 replicates and 300 planted cards per share):

- With no honest batch payers, McCatch missed 0.202 of the MG-t cards (cluster bootstrap 95% 0.115 to 0.295) and Isolation Forest 1.000. Difference 0.798 (95% 0.705 to 0.885): Isolation Forest misses more.
- At the nominal 1% batch-payer mixture among the 20,000 honest cards (our MG-t look-alike, with near-regular sessions and a 5–600 s base period), McCatch missed 0.993 (95% 0.984 to 1.000). At 1%, 2%, 5% and 10% the verdict is a tie in which both detectors miss nearly every planted card.
- The first verdict change on the tested grid lies between the 0% and 1% batch-mixture settings at every alert budget from 0.1% to 5%. The grid does not locate an exact threshold. At the 5% alert budget, the 1% and 2% mixture settings are inconclusive rather than ties. The quantity to check on real data is the share of honest cards in the MG-t corner of the transactions vs distinct-gaps heatmap.

The first locally hash-sealed design (PROTOCOL.md, 30 replicates, 600 planted MG-t cards, top 1000 alerts, no look-alikes):

- Isolation Forest missed 600 of 600; McCatch missed 44 of 600. Difference 0.927, paired cluster bootstrap 95% 0.878 to 0.967. McCatch gives only 11 to 13 distinct scores per replicate; over every tie-break at the cutoff its miss rate lies between 0.053 and 0.138, so the verdict holds.
- Controls on the same cards: ECOD missed 600 of 600; a region rule that is handed the paper's three regions missed 0 of 600 (a separability check, not a contender); Isolation Forest with two diagonal-offset features missed 0.107 (95% 0.065 to 0.156), which shows the offsets carry the information it lacks, not why.
- On MG-$ cards at top 1000, Isolation Forest missed 0 of 300 and McCatch 240 of 300; at 1% the same replicates are inconclusive (-0.007, 95% -0.213 to 0.233).
- McCatch's MG-t catch holds to about 2 s of timing jitter on a 5 s gap and is gone by 5 s (miss rate 0.202 at 0 s, 0.990 at 5 s, at 1%).
- Chance baseline: a random ranking at 1000 alerts would miss about 95% of the planted cards.

Every number above comes from our simulator: 20,000 honest cards over 30 days with a card mix we chose, not the institution's data. The full list, with each limit beside its claim, is in `FINDINGS.md` and `CLAIMS.md`.

## What was reproduced, extended and built

- Reproduced: the authors' McCatch, compiled unchanged against ELKI 0.8.0, scored all 222,027 points of the released HTTP file with AUROC 0.95978 (paper: 0.96); one of its 11 nonsingleton microclusters has 29 members, all 29 labelled attacks (paper text: 30). Label: actual local execution.
- Extended and measured: the planted-burst study under a locally hash-sealed protocol (`PROTOCOL.md`, `results/freeze.json`) with an analysis-only amendment (`AMENDMENT-1.md`), then the look-alike, jitter and budget sweep of `AMENDMENT-2.md` (405 replicates, locally hash-sealed in `results/freeze-amendment2.json` before its replicates ran). Label: clean rerun.
- Checked: second implementations in `validate/` that import none of the study code. For the first design: 40 of 40 checks, 12 of 12 planted corruptions rejected, and a clean rerun that matched all 5,580 miss fields and 240 of 240 McCatch score vectors. For AMENDMENT-2: 27 of 27 checks, 16 of 16 planted corruptions rejected, and a clean rerun in a fresh environment that matched 405 of 405 McCatch score vectors and every compared field, with 0 differences.
- Website: `website/` is a static page with the flip chart across budgets and a comparison where a reader picks a burst cell, a budget and two detectors and compares their misses replicate by replicate, with an export that `website/tools/check_export.py` recomputes. Label: locally QA checked.

## Build the website and inspect a downloaded comparison

From the repository root:

```sh
cd website
npm ci
SITE_URL=https://harsh-fraudguess-detector-study.dhruv249983.chatgpt.site/ npm run build
npm run check
npm run preview
```

Preview serves on 127.0.0.1. The build checks the saved-data projection before generating `website/dist/`. `SITE_BASE` defaults to `./`; `SITE_URL` supplies canonical and social-image addresses. Use the published address above rather than the unreserved configuration fallback.

Download a case record from the website, then check it from the repository root:

```sh
python3 website/tools/check_export.py /path/to/downloaded-case.json
```

This checks counts and rates against saved progress records and compares interval fields with the saved analysis. It does not rerun detectors or independently recompute bootstrap intervals.

## Reproduction prerequisites

The original experiment used a multi-project tree with shared `toolkit/` and `cache/jars/` directories two levels above the package. This standalone release includes `vendor/prt/integrity.py` for imports. It does not include the full `prt` command-line tool or heavy-job scheduler, so `python3 -m prt check-seal` and `prt heavy` are not available here.

For unit tests after setting up the Python dependencies:

```sh
PYTHONPATH=vendor environment/.venv/bin/python -m pytest tests -q
```

That full suite includes generated synthetic examples and bootstrap helpers. The latest publication review ran only ten deterministic feature, cohort, tie-bound, verdict and runner-guard tests; it did not rerun the full suite or the experiment.

Reproducing detector outputs additionally requires the external McCatch source, Java jars and original folder layout described in `environment/README.md`. The HTTP baseline also needs its unshipped input file. Historical commands and rerun scripts remain in `scripts/`; they are research execution tools, not part of the website build. Keep saved results intact and use a separate execution copy with a new run name. Read `SOURCE_RELEASE_NOTES.md` for publication-path changes and historical hash limitations.

## Evidence labels

`actual local execution` (the HTTP baseline and runs eval1 and a2run1), `clean rerun` (eval2 matched eval1 exactly; a2run2 matched a2run1 exactly), `separately implemented local validation` (the second implementations in `validate/`), `authored diagnostic` (post hoc counts from stored fields), `locally frozen` (design facts), `locally QA checked` (the site), `proposed` (the paper's plan), `unrun` (Gen2Out and the items listed in `FINDINGS.md`).

## Limits

- The background is our simulator (85% ordinary cards, 10% recurring payments, 5% busy small-amount cards, plus batch payers in AMENDMENT-2), not checked against real card data. The batch payer kind is our assumption.
- The region rule knows the three regions by construction, so its low misses show the regions are separable in our data, not that a hand-tuned rule would work on real data.
- Planted cards are new cards whose whole history is one burst; bursts inside long honest histories were not tested.
- The axis-parallel reading of Isolation Forest's MG-t misses is consistent with the results, not established; Extended Isolation Forest, the direct test, was not run.
- Gen2Out, the second detector the paper names, was not run: it was outside both sealed designs and did not fit the time box.
- Wilson intervals on card counts ignore clustering within a replicate; read the cluster bootstrap intervals.

## Licences and credits

Our code and text are MIT (`LICENSE`). Data sources and dependency licences are in `DATA_AND_LICENSES.md`; the site's kit, fonts and icons in `THIRD_PARTY_NOTICES.md`. FraudGuess and McCatch are the work of their authors; McCatch is cited, not redistributed.

An independent study of FraudGuess (Cordeiro, Lee, Faloutsos); not affiliated with or endorsed by its authors, Carnegie Mellon University or the data provider.

## Reading the batch-mixture result

Batch percentages are sampling probabilities among honest cards, not fixed observed counts. The saved nominal 1% setting produced 174–225 batch payers per replicate. `PUBLICATION_CLARIFICATIONS.md` and `publication/mixture-check.json` document the source and correction; the historical findings and claim records are retained.
