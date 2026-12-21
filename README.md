# Planted fraud bursts: when the outlier detectors planned for FraudGuess stop catching them

FraudGuess (Cordeiro, Lee, Faloutsos, arXiv 2509.15493v2) finds new fraud types by plotting four per-card features as heatmaps; an analyst marks the suspicious cards by hand. Its Sec. 3.3 says the authors plan to hand that marking step to outlier detectors "like Isolation Forest, Gen2Out, etc."; a human still labels the marked groups (Algorithm 1, line 6). FraudGuess releases no code or data. This study rebuilds the four features on simulated transactions, plants the paper's three burst shapes (MG-t, MG-$, Small-$) and counts how many planted cards each detector leaves outside its alert budget, with and without honest cards that look like the bursts.

## Question

If the marking step is automated, how many planted fraud cards does each candidate detector miss, on which burst shapes, and how many honest look-alike cards does it take to change the answer?

## Finding

Budgets are fractions of a 20,020-card cohort (20,000 honest cards plus 20 planted). The fixed budgets of 100 and 1000 alerts are 0.50% and 4.995% of it.

The flip-point rule (AMENDMENT-2, 1% budget = 200 of 20,020 cards, MG-t cards with 40 transactions and 5 s gaps in groups of 20, 15 replicates and 300 planted cards per share):

- With no honest batch payers, McCatch missed 0.202 of the MG-t cards (cluster bootstrap 95% 0.115 to 0.295) and Isolation Forest 1.000. Difference 0.798 (95% 0.705 to 0.885): Isolation Forest misses more.
- With batch payers at 1% of the cohort (an automated payer whose gaps inside a session are one fixed period of 5 to 600 s; our assumption for an MG-t look-alike), McCatch missed 0.993 (95% 0.984 to 1.000). At 1%, 2%, 5% and 10% the verdict is a tie in which both detectors miss nearly every planted card.
- The flip falls between 0% and 1% batch share at every budget from 0.1% to 5%. The quantity to check on real data is the share of honest cards in the MG-t corner of the transactions vs distinct-gaps heatmap.

The first sealed design (PROTOCOL.md, 30 replicates, 600 planted MG-t cards, top 1000 alerts, no look-alikes):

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

## How to run

Setup details are in `environment/README.md` (uv, a JDK 11 or newer, the pinned ELKI jars and the McCatch source, which is not shipped here because it has no licence file).

```
cd environment && uv sync --frozen && cd ..
environment/.venv/bin/python -m pytest tests -q
PYTHONPATH=../../toolkit python3 -B -m prt check-seal .
environment/.venv/bin/python scripts/run_baseline_http.py <run-name>
environment/.venv/bin/python scripts/run_extension.py <run-name> --workers 4
environment/.venv/bin/python scripts/analyze_extension.py <run-name>
environment/.venv/bin/python validate/validate_extension.py <run-name> <record-name>
bash scripts/rerun_clean.sh <run-name>
environment/.venv/bin/python scripts/run_amendment2.py <run-name> --workers 6
environment/.venv/bin/python scripts/analyze_amendment2.py <run-name>
environment/.venv/bin/python validate/validate_amendment2.py <run-name> <output.json>
bash scripts/rerun_clean_a2.sh <run-name>
```

The runners refuse to overwrite an existing run folder, so pick a new run name. On an Apple M4 Pro the first design takes about 15 minutes with 4 workers, AMENDMENT-2 about 26 minutes with 6 workers, and the HTTP baseline about 140 s.

Site:

```
cd website && npm ci && npm run build && npm run check && npm run preview
```

`npm run preview` serves on 127.0.0.1 only. `SITE_BASE` sets the base path (default `./`) and `SITE_URL` the absolute address used for og:image and canonical links.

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

## Running the scripts from this repository

The scripts import one helper module, prt.integrity (file hashes and run receipts), which is included in vendor/prt/. Run them from the repository root with PYTHONPATH=vendor, for example `PYTHONPATH=vendor python3 -B scripts/<script>.py`. Where a command above sets PYTHONPATH=../../toolkit, use PYTHONPATH=vendor instead.
