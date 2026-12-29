# Findings

> Publication clarification, 29 December 2026: the batch-payer percentages below are sampling probabilities among the 20,000 honest cards. At the nominal 1% setting, the 15 saved replicates contain 174–225 batch payers, rather than exactly 200 each. The original body is retained below; its fixed-count sentence is corrected by this notice. Miss rates, alert budgets and verdicts are unchanged. See [the clarification](PUBLICATION_CLARIFICATIONS.md) and [saved-count check](publication/mixture-check.json).

FraudGuess (Cordeiro, Lee, Faloutsos, arXiv 2509.15493v2) marks suspicious cards on its feature heatmaps by hand. Its Sec. 3.3 says the authors plan to hand that marking step to outlier detectors "like Isolation Forest, Gen2Out, etc."; a human still labels the marked groups (Algorithm 1, line 6). FraudGuess releases no code or data. This study rebuilds its four per-card features on synthetic transactions, plants the paper's three burst shapes (MG-t, MG-$, Small-$) and counts how many planted cards each candidate detector leaves outside its alert budget. The fixed budgets of 100 and 1000 alerts share their integers with the paper's Prec@100 and Prec@1000 (Table 2). On our cohort of 20,020 cards they are 0.50% and 4.995% of all cards, a looser operating point than on the paper's million-scale data. This round adds budgets of 0.1%, 0.25%, 0.5%, 1%, 2% and 5% of the cohort. Everything below comes from our own simulator, not from the institution's data.

The registered result of PROTOCOL.md still holds: on MG-t cards with no honest look-alikes, Isolation Forest misses all of them and McCatch few. The new sweep (AMENDMENT-2) shows how narrow that result is. Once 1% of the honest cards are batch payers with a fixed short period, McCatch also misses nearly every MG-t card.

## Primary result (PROTOCOL.md, run eval1)

At the top-1000 budget (4.995% of 20,020 cards), on MG-t cards (40 transactions each, 5 s gaps, no jitter, groups of 20), over 30 replicates and 600 planted cards:

- Isolation Forest (scikit-learn, 100 trees, five seeds per replicate) missed 600 of 600 (miss rate 1.000; Wilson 95% 0.994 to 1.000).
- McCatch (the authors' Java code, a = 15, b = 0.1, c = 0.1) missed 44 of 600 (0.073; Wilson 95% 0.055 to 0.097; cluster bootstrap 95% 0.032 to 0.122).
- Paired difference, Isolation Forest minus McCatch: 0.927, paired cluster bootstrap 95% 0.878 to 0.967 (2,000 resamples, the sealed analysis) and 0.880 to 0.967 (10,000 resamples, AMENDMENT-1.md). The interval lies above the registered 0.10 margin, so the registered verdict is "Isolation Forest misses more". Isolation Forest missed every card in every replicate, so this interval reflects only how McCatch's misses spread across replicates.
- McCatch's 44 misses are concentrated: 20 of 30 replicates miss no card, and one replicate misses 10 of its 20.
- Ties at the cutoff (re-scored from the stored score vectors, AMENDMENT-2). McCatch gives only 11 to 13 distinct scores per replicate, so many cards tie at the cutoff. Over 20 seeded tie-break draws per replicate its top-1000 miss rate is 0.077 (cluster 95% 0.037 to 0.121), and the exact bounds over all tie-breaks are 0.053 to 0.138. Even the worst bound leaves a difference of 0.862, above the margin.
- Percentile-matched budgets on the same 30 replicates: at 1% (200 of 20,020) McCatch misses 0.179 (cluster 95% 0.108 to 0.255; tie bounds 0.138 to 0.350) and at 0.1% (20 of 20,020) 0.479 (0.342 to 0.616; tie bounds 0.353 to 0.592). Isolation Forest misses 1.000 at both. Differences 0.821 (0.744 to 0.892) and 0.521 (0.384 to 0.656), both "Isolation Forest misses more".

Label: actual local execution (run eval1), separately implemented local validation, clean rerun (run eval2 matched eval1 exactly). The tie bounds and percentile columns come from the AMENDMENT-2 re-scoring (75 of 75 McCatch score hashes and 870 of 870 sealed miss fields equal to eval1), checked by its second implementation and reproduced exactly by the AMENDMENT-2 clean rerun (results/amendment2-rerun.json, 0 differences).

## New result: the AMENDMENT-2 flip-point rule (run a2run1)

AMENDMENT-2 was locally hash-sealed before any of its evaluation replicates ran. Its primary endpoint: along the share of honest batch payers (an automated payer whose gaps inside a session are one fixed card-specific period of 5 to 600 s, our MG-t look-alike), at the 1% budget (200 of 20,020 cards), the verdict of Isolation Forest minus McCatch on MG-t cards (size 40, group 20, no jitter), 15 replicates and 300 planted cards per share.

| Batch share | Isolation Forest miss | McCatch miss (cluster 95%) | Difference (cluster 95%) | Verdict |
|---|---|---|---|---|
| 0% | 1.000 | 0.202 (0.115 to 0.295) | 0.798 (0.705 to 0.885) | Isolation Forest misses more |
| 1% | 1.000 | 0.993 (0.984 to 1.000) | 0.007 (0.000 to 0.015) | tie |
| 2% | 1.000 | 0.995 (0.989 to 1.000) | 0.005 (0.000 to 0.011) | tie |
| 5% | 1.000 | 0.993 (0.985 to 1.000) | 0.007 (0.000 to 0.015) | tie |
| 10% | 1.000 | 0.996 (0.989 to 1.000) | 0.004 (0.000 to 0.011) | tie |

- The verdict flips between 0% and 1%. "Tie" here means both detectors miss nearly every planted card, not that both catch them.
- The flip sits between 0% and 1% at every budget from 0.1% to 5% of the cohort and at the fixed 100 and 1000. At the 5% budget the 1% and 2% cells are inconclusive (McCatch 0.954 and 0.957, Isolation Forest 0.822 and 0.871).
- The grid cannot place the flip more finely than between 0% and 1%; at 1%, 200 batch cards are in each replicate.
- The rule the authors can check on their own data is a count of the honest cards in the MG-t corner of the transactions vs distinct-gaps heatmap. In our simulator, a batch share of 1% of the cohort was enough for McCatch to lose MG-t at every budget up to 5%.

Label: actual local execution (405 of 405 replicates, 405 McCatch receipts, 0 errors), separately implemented local validation (27 of 27 checks, 16 of 16 planted corruptions rejected). Clean rerun (run a2run2 matched a2run1 exactly: results/amendment2-rerun.json, 0 differences; results/amendment2-rerun-validation.json, 26 of 26 checks).

## Controls beside it

- Region rule (an automated analyst that is handed the paper's three regions): a separability check, not a contender, because it knows the regions by construction. On MG-t at 1% it missed 0.000 with 0%, 1% and 2% batch payers, 0.348 (cluster 95% 0.215 to 0.485) with 5% and 1.000 with 10%. On the eval1 primary cell it missed 0 of 600 at both fixed budgets.
- ECOD (PyOD defaults): missed 600 of 600 on the eval1 primary cell at both fixed budgets, and 1.000 on MG-t in every sweep cell at 1%.
- Isolation Forest on each of the six 2D feature pairs that FraudGuess draws as heatmaps, a card taking its largest pair score (iforest_pairs, closer to how the paper marks cards): on MG-t at 1% it missed 1.000 or 0.999 in every cell. At the 5% budget it missed 0.479 (cluster 95% 0.352 to 0.603) with no look-alikes, 0.000 with 1% and 2%, 0.296 with 5% and 0.851 with 10%. On MG-$ and Small-$ at 1% it missed 0.000 in every cell.
- Isolation Forest with the two diagonal offsets added as features (log n minus log distinct gaps, log n minus log distinct amounts): miss rate 0.107 at top 1000 on the eval1 primary cell (cluster 95% 0.065 to 0.156), against 1.000 for plain Isolation Forest. At 1% it missed 0.991.

## Secondary results

- Positive-gap jitter (AMENDMENT-2, batch share 0, 1% budget, paired on the same 15 backgrounds). McCatch missed 0.202 at 0 s, 0.223 at 1 s, 0.223 at 2 s, 0.990 at 5 s and 0.981 at 10 s. Paired 5 s minus 0 s: 0.789 (cluster 95% 0.700 to 0.874); 2 s minus 0 s: 0.021 (-0.134 to 0.184). Isolation Forest missed 1.000 and the region rule 0.000 at every jitter. McCatch's MG-t catch holds to about 2 s of jitter on a 5 s gap and is gone by 5 s.
- Sealed jitter cell (eval1, MG-t size 40, jitter 10 s, 15 replicates, 300 cards). The sealed code clips nonpositive gaps to 1 s (fgsim.burst uses max(gap, 1)), so 7 of the 21 jitter draws give a 1 s gap. McCatch missed 243 of 300 at top 1000 (0.810, cluster 95% 0.760 to 0.857); Isolation Forest missed 300 of 300 (1.000). Paired on the same 15 replicates, McCatch jitter 10 s minus jitter 0 s is 0.755 (0.692 to 0.814) at top 1000 and 0.862 (0.773 to 0.931) at 1%.
- MG-$ (every amount $0.99) along the share of honest recurring-payment cards, 1% budget, 300 cards per share: at 0% Isolation Forest missed 0.713 and McCatch 0.067 (difference 0.647, cluster 95% 0.474 to 0.801, Isolation Forest misses more); at 5% Isolation Forest 0.682 and McCatch 0.933 (difference -0.251, -0.329 to -0.160, McCatch misses more); at 10% and 20%, inconclusive. At the 5% budget McCatch misses more from 5% on (0.933, 0.733 and 0.600 against 0.000). At 0.1% Isolation Forest missed 1.000 at every share. The eval1 reversal (top 1000: Isolation Forest 0 of 300, McCatch 240 of 300, difference -0.800, cluster 95% -1.0 to -0.6) holds at that budget only; at 1% the same eval1 replicates give -0.007 (-0.213 to 0.233), inconclusive.
- Small-$ (amounts of $1, $1.50 or $2) along the share of honest small-amount cards: McCatch missed at most 0.0065 at every share and budget. Isolation Forest missed 1.000 at budgets of 0.1% to 0.5%, and 0.043, 0.111, 0.152 and 0.323 at 1% for shares of 0%, 2.5%, 5% and 10%. On eval1 at top 1000 both missed 0 of 300: an observed tie, not shown equivalence.
- Tight budgets. At 0.1% of the cohort (20 alerts per replicate), Isolation Forest missed 6,300 of 6,300 planted cards across all 21 sweep cells and all three shapes.
- Group size (eval1). Isolation Forest missed single MG-t cards 30 of 30, and its top-1000 miss rate was 1.000, 1.000, 1.000 and 0.978 at group sizes 1, 5, 20 and 50; McCatch missed 0 of 30 single cards. Single-card misses show that masking of large groups is not needed to produce these misses; they do not rule masking out. The pattern is consistent with Isolation Forest's axis-parallel cuts: an MG-t card is extreme only jointly (many transactions and few distinct gaps), while many honest cards share each single feature value. That mechanism is not established; Extended Isolation Forest or a rotated-feature run, the direct test, was not run. The diagonal offsets lower the miss rate, which shows they carry the information Isolation Forest lacks, not why it lacks it.
- Top-100 budget (eval1). Isolation Forest missed between 0.963 and 1.000 of the planted cards in every one of the 13 planted cells, including the MG-$ and Small-$ cells it catches at top 1000.
- False alarms with nothing planted (eval1, 15 backgrounds, 1,500 top-100 slots). Region rule: 1,024 of 1,500 slots on honest busy small-amount cards (5% of the background). McCatch: 995 of 1,500 on honest recurring-payment cards (10% of the background). Those two concentrate on one small honest kind. Isolation Forest gave 1,351 of 1,500 to ordinary cards, which are 85% of the background, so its false alarms roughly follow the base rate.

## Baseline reproduction

The authors' McCatch, compiled unchanged against ELKI 0.8.0 from Maven Central (the released pom asks for ELKI 0.7.6, which is not there), on all 222,027 points of the released HTTP file: AUROC 0.95978 by ELKI (the paper reports 0.96). scikit-learn with averaged ties gives the same value; with 15 distinct scores and the same tie convention that is a transcription check, not a second measurement. McCatch returned 11 nonsingleton microclusters; one has 29 members, all 29 labelled attacks (the paper's text says 30; the released plotting script picks a 29-member cluster). Label: actual local execution.

## Checks on the numbers

- eval1: a second implementation that imports none of the study code recomputed all 152 cell, scorer and budget miss counts from the stored per-replicate miss records, passed 40 of 40 checks and rejected 12 of 12 planted corruptions; on eval2 it passed 33 of 33 and again rejected 12 of 12. It re-aggregated stored per-seed miss counts; it did not recompute ranks from score vectors, which the AMENDMENT-2 second implementation does.
- eval1 clean rerun: a fresh environment and a fresh McCatch build (byte-identical classes) reproduced every one of the 5,580 miss fields and 240 of 240 McCatch score vectors exactly; 0 differences.
- AMENDMENT-2: a second implementation (numpy only) rebuilt the 405-replicate cohort from the amendment text and recomputed McCatch ranks, distinct scores and exact tie bounds at all 8 budgets from the 405 stored score vectors, every rate, paired difference, verdict and flip rule. It passed 27 of 27 checks and rejected 16 of 16 planted corruptions. Its own 10,000-resample intervals agree with the stored ones within its stated tolerance and give the same verdicts.
- AMENDMENT-2 clean rerun: a fresh venv outside environment/ (removed after the run) and a fresh McCatch build (byte-compared classes) reran all 405 replicates as run a2run2. It matched a2run1 in all 458,700 compared progress fields, 405 of 405 McCatch score vectors, 405 of 405 receipts and 10,865 analysis fields, with 0 differences (timings excluded; results/amendment2-rerun.json). The second implementation passed 26 of 26 checks on a2run2 and rejected 16 of 16 planted corruptions (results/amendment2-rerun-validation.json).

## Errata for sealed text

PROTOCOL.md and AMENDMENT-1.md stay unedited; these sentences in them are corrected here.

- PROTOCOL.md Question, "the budgets of the paper's Table 2": the integers match Table 2's Prec@100 and Prec@1000; the operating point does not (0.50% and 4.995% of 20,020 cards).
- PROTOCOL.md Data, "gaps of 5 s plus uniform integer jitter in [-j, j]": the sealed code clips each gap to at least 1 s, so at j = 10 s, 7 of 21 draws give 1 s. AMENDMENT-2 reruns jitter with positive gaps only.
- PROTOCOL.md Status, "Registered 2026-12-09": the protocol is locally hash-sealed, with no external timestamp, and its hypothesis was written after a 5-replicate development probe on the same simulator.
- PROTOCOL.md Secondary measures, "points to the axis-parallel mechanism rather than masking": the results are consistent with that mechanism; they do not establish it.
- PROTOCOL.md Unrun, Gen2Out "(no licence file; 18 minutes on HTTP in McCatch Table VI)": neither is the reason it was not run (see Unrun); the 18 minutes was for 222,027 HTTP points, not 20,000 cards.
- BASELINE_FIDELITY.md tolerance, "one nonsingleton microcluster with 28 to 32 members": the run returned 11 nonsingleton microclusters, one of them with 29 members. The criterion is met if read as "such a microcluster exists", not if read as "exactly one nonsingleton microcluster".
- Earlier FINDINGS.md wording withdrawn: "150 of 150 replicate-seed pairs differ" (these are not 150 independent units, and Isolation Forest was constant); "the design could resolve differences of about 0.25 or larger" (no test or outcome model was named for it); "rules out masking"; "each detector's false alarms fall on one honest kind" (not true of Isolation Forest).

## What failed or went against the plan

- The first protocol draft pooled the three burst shapes. The development probe (5 replicates) showed the two detectors fail on different shapes, so the design was changed before the seal: MG-t is the primary and MG-$ a registered secondary.
- The idea that started the study, masking of large groups in Isolation Forest, is not what we found: its misses do not depend on group size.
- McCatch's MG-t advantage, the registered result, does not survive a 1% share of honest batch payers in AMENDMENT-2, nor 5 s of positive-gap jitter.
- The eval1 MG-$ reversal holds at the 5% budget but not at 1% on the same replicates.
- The 72-replicate development check waited 60 minutes for a compute slot and was stopped unrun; it never ran, so it validates nothing.
- The first attempt of the sealed eval1 run was killed while still queued, before the runner started; the second attempt ran all 240 replicates with 0 McCatch errors.

## Limits

- The background is our simulator: 20,000 honest cards over 30 days with a card mix we chose (85% ordinary, 10% recurring payments, 5% busy small-amount cards in PROTOCOL.md; AMENDMENT-2 varies these shares and adds batch payers). The batch kind is our assumption, not taken from the paper. None of it is checked against real card data, and none is available. Every number here is a statement about this simulator.
- The flip-point rule says where the verdict changes in our simulator; the share of look-alikes in the institution's data is unknown to us.
- Planted cards are new cards whose whole history is one burst. Bursts inside long honest histories were not tested.
- Detectors see the four FraudGuess features on a log scale. The paper does not state the time resolution for counting distinct gaps; we use 1 s, with 10 s as a sensitivity check for the region rule only.
- Within a replicate, cards are clustered, so the Wilson intervals (on card counts) are narrower than they should be; read the cluster bootstrap over replicates. Replicate-seed pairs are not independent units. With 15 replicates, intervals move in steps of about 1/15, and an all-zero cell (both 0 of 300) is an observed tie, not shown equivalence.
- The HTTP file carries only a 0/1 label, so we cannot confirm that the 29-member microcluster is the paper's 'DoS back' attacks.

## Unrun

- Gen2Out, the second detector the paper names. It was outside the sealed design and AMENDMENT-2, and a subsampled run did not fit the time box. Its missing licence file is not the reason: McCatch also has none and was run from private/ without redistributing its code.
- MG-t bursts inside existing honest histories (10, 40 or 100 prior transactions), Extended Isolation Forest, and a feature ablation.
- A finer look-alike grid between 0% and 1%.
- The 72-replicate development check: `cd toolkit && python3 -m prt heavy -- <pkg>/environment/.venv/bin/python <pkg>/scripts/dev_check.py dev1`.
- Any test on real transaction data.
