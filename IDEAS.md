# IDEAS

## Candidates

1. Group masking. Plant lockstep groups of G identical-pattern cards and measure each detector's miss rate at top 100 and top 1000 alerts as G grows. Mechanism: copies of the group inside Isolation Forest's subsample lengthen its isolation path, while McCatch is built to report microclusters.
2. Timing jitter and gap resolution. Plant MG-t bursts with integer jitter of 0 to 10 s and count distinct gaps at 1 s and at coarser bins. Mechanism: jitter multiplies distinct gaps, so the MG-t coordinate collapses toward the diagonal.
3. Automated region rule versus generic detectors. Turn the paper's three marked regions into a score (an automated analyst) and compare it with Isolation Forest, ECOD and McCatch on the same planted cards and on a background with nothing planted (false alarms).
4. Burst hidden inside an honest history. Plant bursts on existing honest cards instead of new cards and measure how much honest history it takes to hide a burst of a given size.
5. Feature ablation. Drop one of the four features at a time and measure the change in miss rate, testing whether the median amount or the distinct-amount count carries the Small-$ and MG-$ signal.
6. McCatch fidelity on HTTP. Rebuild the authors' McCatch against the public ELKI 0.8.0 and re-score HTTP (AUROC 0.96, 30-point microcluster). This is the baseline, not the extension.

## Novelty check

Searched on 2026-12-09 for about 10 minutes (OpenAlex search API and the citing-works filter):

- FraudGuess citing works: one (OpenAlex W7203455346, 2026, https://doi.org/10.59543/jidmis.v3.1616), not an evaluation of automated marking.
- SCiForest, "On Detecting Clustered Anomalies Using SCiForest" (Liu, Ting, Zhou, ECML PKDD 2010, https://doi.org/10.1007/978-3-642-15883-4_18): masking of clustered anomalies by Isolation Forest on generic data. Closest to candidate 1, but not on FraudGuess features or bursts.
- ADBench (Han et al., NeurIPS 2022, https://doi.org/10.48550/arxiv.2206.09426): synthetic clustered anomalies in generic tabular benchmarks; no card-level lockstep features.
- Gen2Out (Lee et al., IEEE BigData 2021, https://doi.org/10.1109/bigdata52589.2021.9671550): ranks point and group anomalies; HTTP and other generic sets.
- ECOD (Li et al., IEEE TKDE 2022, https://doi.org/10.1109/tkde.2022.3159580): tail-probability scoring per feature, which by construction cannot see joint structure such as "many transactions and few distinct gaps".
- Type-aware evaluation of journal-entry anomaly detectors under a review budget (arXiv 2610.06133, 2026, https://doi.org/10.48550/arxiv.2610.06133): per-type recall at a budget with injected typed anomalies on ledgers. Same evaluation idea (budgeted recall per anomaly type), different domain and features.

None of these measures the miss rate of the detectors FraudGuess plans to use, on FraudGuess's features, for its three burst shapes. Candidates 1 to 3 are not found in this search; candidate 1 has the strongest known mechanism.

## Chosen hypothesis

Candidates 1 and 3 together, with 2 as a secondary factor. Refined after the development probe (PROTOCOL.md, Status at registration).

Hypothesis: on FraudGuess's four per-card features, Isolation Forest (the first detector the paper names) misses most planted MG-t cards at the top-1000 budget, while McCatch does not. Mechanism: an MG-t card is extreme only jointly (many transactions, few distinct gaps) and sits off the diagonal where honest cards lie; axis-parallel isolation ranks marginal extremes first. Registered second contrast: for MG-$ cards the order reverses (McCatch misses, Isolation Forest does not).

Outcomes that can be told apart:
- Axis-parallel mechanism: Isolation Forest misses single MG-t cards as often as groups of 20 or 50, and adding the two diagonal offsets as features (iforest_diag) lowers its miss rate.
- Masking mechanism: Isolation Forest's miss rate rises with group size and is low for single cards.
- Not supported: the paired difference is inside the 0.10 equivalence margin.
- Inconclusive: the interval covers the margin.
