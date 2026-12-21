# src

`fgsim.py`: the transaction simulator (honest card mix, the three planted burst shapes with size, group size and timing jitter), the four FraudGuess per-card features, the region rule, miss counting with seeded tie-breaks and the Wilson interval. Sealed in `results/freeze.json`.

`fgsim_a2.py`: the AMENDMENT-2 additions: a background with adjustable look-alike shares, the honest batch payer kind (our MG-t look-alike), MG-t bursts with positive gaps only, Isolation Forest per 2D heatmap pair, and tie-aware miss counting at any budget. With the PROTOCOL.md shares it returns `fgsim.background` exactly. Sealed in `results/freeze-amendment2.json`.
