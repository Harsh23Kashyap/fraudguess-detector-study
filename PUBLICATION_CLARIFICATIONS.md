# How to read the batch-payer percentages

The batch values in this study are mixture settings: each of the 20,000 honest cards is sampled from the chosen card-type probabilities. They are not fixed realized shares of the 20,020-card cohort, which also contains 20 planted cards.

At the nominal 1% batch-payer setting, the 15 saved replicates contain between 174 and 225 batch payers. The statement in the original FINDINGS.md body that every replicate contains 200 is corrected by the notice now placed above that body. The original text remains available for the historical record. The count check and its source hash are in publication/mixture-check.json; the saved per-replicate honest_kind_counts fields provide the counts directly. No simulator or detector was rerun to obtain them.

The honest batch-payer type has near-regular sessions, with a card-specific period plus one-second jitter. It is an authored simulator assumption, not an observed card population. The mixture grid only identifies the first tested change in verdict between 0% and 1%; it does not establish an exact or transferable threshold.

The website now distinguishes the first top-1000 experiment from the separate 1%-alert-budget sweep, labels the batch axis as a mixture setting, and states that each replicate contains 20,020 cards. Its 1%-budget narrative is explicitly scoped to that budget, while the interactive readout follows the chosen budget. It also distinguishes the paper’s proposed automated marking step from the study’s candidate-detector comparison.

Miss rates, intervals, budgets, verdicts, claims, saved scores and scientific source are unchanged. The public FINDINGS.md gains a notice; removing that notice restores the preceding public file byte for byte. The immutable uploaded archive is untouched. MANIFEST.sha256 is retained from the previous release; RELEASE_FILES.sha256 inventories the current tracked release, excluding itself.
