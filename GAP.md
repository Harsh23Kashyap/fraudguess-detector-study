# GAP

Paper: Cordeiro, Lee, Faloutsos, "FRAUDGUESS: Spotting and Explaining New Types of Fraud in Million-Scale Financial Data", arXiv 2509.15493v2. Detector used for the runnable part: McCatch (Sanchez Vinces, Cordeiro, Faloutsos, ICDE 2024, arXiv 2403.08027).

## Demonstrated

- FraudGuess computes four features per card (Sec. 3.3): number of transactions, number of distinct inter-arrival times, number of distinct amounts, median amount. It draws a log-log heatmap for each feature pair, and an analyst marks outlying regions by hand (Algorithm 1, line 5). A second human step labels the marked groups (line 6).
- Three regions are named: MG-t (many transactions, few distinct gaps), MG-$ (many transactions, few distinct amounts) and Small-$ (many transactions, small median). Their overlaps define Double Machine-gun, Penny Hunter and Bursty Poster (Fig. 2b).
- Evidence: one card per behaviour from a private, million-scale data set of one financial institution (cards '93522', '6269035', '5653936'), judged by that institution's experts. Two of the three behaviours were judged fraudulent or suspicious; Bursty Poster could not be resolved.
- Table 2 (appendix) reports supervised and Isolation Forest scores (AP, Prec@100, Prec@1000) for the institution's existing fraud labels, not for the three new behaviours.
- Sec. 3.3 states that the marking is manual now and that the authors plan to use outlier detectors from Sec. 2, "like Isolation Forest, Gen2Out, etc.", for it.
- McCatch (the group's microcluster detector, named in FraudGuess Sec. 2) reports AUROC 0.96 on HTTP (222,027 points) and a 30-point microcluster of 'DoS back' attacks (Sec. V-D).

## Reproducible here

- FraudGuess: no code and no data are released ("Pending approval by the Anonymous Financial Institution"). Its features are fully specified except the time resolution for counting distinct gaps, so they can be rebuilt on synthetic transactions. Nothing in FraudGuess's own results can be re-scored.
- McCatch: the authors' Java code and the HTTP file are public (no licence file, so used privately). The HTTP AUROC and the microcluster are the reproduction target (BASELINE_FIDELITY.md).
- Isolation Forest (scikit-learn) and ECOD (PyOD) have licensed implementations. Gen2Out's repository has no licence file.

## Weakness

- The step the paper plans to automate has no measured error. There is no miss rate, false-alarm rate or agreement figure for the manual marking, and none for the planned detectors on the three behaviours.
- The three behaviours are lockstep by definition: many cards may repeat one pattern. Isolation Forest is known to lose clustered anomalies when copies of the group fill its subsample (masking; Liu, Ting, Zhou, ECML PKDD 2010, SCiForest). FraudGuess names Isolation Forest first but does not test it on groups of identical cards.
- The distinct-gap feature has no stated resolution. A few seconds of jitter turns one repeated gap into many distinct gaps, so an MG-t card can leave the marked corner. The paper's own card '93522' shows 13 visible gaps that are all distinct at 1 s (Fig. 1b).
- One institution, one example card per behaviour, no counts of marked cards.

## Prior work

- FraudGuess itself: no evaluation of automated marking (read 8 of 8 pages).
- OpenAlex lists one citing work of FraudGuess as of 2026-12-09 (W7203455346, a 2026 survey-style article on banking fraud); it reports no automated-marking experiment.
- Masking of clustered anomalies by Isolation Forest: SCiForest (Liu et al. 2010) and the McCatch paper's cardinality and isolation axioms. These study generic data, not FraudGuess's per-card lockstep features.
- Benchmarks with synthetic anomaly types: ADBench (Han et al., NeurIPS 2022) includes clustered anomalies in generic tabular data; a 2026 type-aware evaluation of journal-entry anomaly detectors under a review budget (arXiv 2610.06133) measures per-type recall at a budget on ledgers. Neither uses FraudGuess's features or burst shapes.
- Gen2Out (Lee et al., IEEE BigData 2021) and McCatch rank group anomalies; neither is tested on card-level lockstep bursts.

## Outcomes

- Useful: a per-detector miss rate at the paper's alert budgets (top 100 and top 1000 cards) for each planted burst shape, with intervals, and a mechanism that explains where a detector fails (group size, jitter). Either direction is useful if the interval excludes the equivalence margin.
- Tie: detectors within the equivalence margin of each other on the primary cell; reported as "no difference at this cohort size", with the interval.
- Failure: the baseline McCatch build does not reproduce HTTP within tolerance (then McCatch results are reported as unverified), or the synthetic background makes every planted burst trivially caught by every detector (miss rate 0 everywhere, so nothing is learned). The development check below tests for the second case before the seal.
