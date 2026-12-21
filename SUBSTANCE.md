# Substance

## What an expert learns

On FraudGuess's four per-card features over our simulator, McCatch catches most planted MG-t cards that Isolation Forest misses entirely (at 1% of 20,020 cards: 0.202 of 300 missed against 1.000, difference 0.798, 95% 0.705 to 0.885), but that advantage is gone once honest batch payers make up 1% of the cohort (McCatch 0.993 missed, a tie in which both detectors miss nearly every planted card), so whether automated marking works on MG-t depends on how crowded the MG-t corner of the authors' own heatmap is.

## Strongest objection

The batch payer kind that flips the result is our own assumption, and the whole background is our simulator, with planted cards whose whole history is one burst. Real data could hold far fewer honest cards in the MG-t corner, or far more, and real bursts could hide inside long honest histories; either would move every miss rate here. What the study does give the authors is a quantity to check on their data (the share of honest cards in that corner) and a measured answer for each level we tried: the verdict flips between 0% and 1% at every budget from 0.1% to 5%. The grid cannot place the flip more finely. A clean rerun of AMENDMENT-2 in a fresh environment reproduced every compared field, with 0 differences.

## Auditor verdict

Accept (fix round 1, 15 Dec 2026). The expert sentence holds against the stored results: 0.202 against 1.000 at 1% of 20,020 cards, difference 0.798 (95% 0.705 to 0.885), McCatch 0.993 once batch payers are 1%, and the flip falls between 0% and 1% at every budget from 0.1% to 5%. AMENDMENT-2 was sealed 8 seconds before its run started, its second implementation passed 27 of 27 checks with 16 of 16 planted corruptions rejected, and a clean rerun matched with 0 differences. Not thin: the result changes how the authors would read automated marking on MG-t, and it names a quantity they can check on their own data. One nuance for readers: at the 5% budget the verdict after the flip is "inconclusive" rather than "tie" (McCatch misses more there, by less than the 0.10 margin).
