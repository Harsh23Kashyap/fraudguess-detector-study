# SELECTION

Checked 2026-12-09. Candidates are papers from 2023 on with Christos Faloutsos (Carnegie Mellon University) as an author, found through OpenAlex (author A5035605036, works filtered for anomaly, fraud, outlier and microcluster) and his homepage project list. Authorship and affiliations come from the paper PDF where it was read, otherwise from the OpenAlex record. Licences were read from the repository at raw.githubusercontent.com (LICENSE, LICENSE.md, LICENSE.txt, COPYING).

Feasibility gate: authorship verified; paper open access; artifact (code) available with a readable licence, or a method specified well enough to reimplement; data public or replaceable by licensed synthetic data; compute fit for a CPU-only Apple laptop (M4 Pro, 14 cores, 48 GB) with free tools and no Docker; and a scale at which the paper's effect still shows.

Substance scores: scientific value (30), centrality to his current work (25), headroom for a new result (20), scale invariance (15), application and fit (10).

FraudGuess, which his homepage lists as the ongoing "Fraud detection in financial networks" project, is considered first.

## 1. FRAUDGUESS: Spotting and Explaining New Types of Fraud in Million-Scale Financial Data

- Venue and year: arXiv 2509.15493, v2 dated 4 Oct 2025 (cs.LG); not yet in a proceedings.
- Authors: Robson L. F. Cordeiro, Meng-Chieh Lee, Christos Faloutsos, all Carnegie Mellon University (paper page 1). Faloutsos is 3 of 3 (last).
- Open access: https://arxiv.org/abs/2509.15493
- Code: none. Paper: "Pending approval by the Anonymous Financial Institution (AFI), we will open-source our code along with synthetic data in the appropriate format."
- Data: private million-scale card transactions from an anonymous financial institution. Licensed substitutes: Sparkov transaction generator (https://github.com/namebrandon/Sparkov_Data_Generation, MIT, read LICENSE.md) and IBM TabFormer synthetic card transactions (https://github.com/IBM/TabFormer, Apache-2.0, read LICENSE).
- Gate: authorship pass; access pass; artifact fail as released code, pass as a reimplementation (the four per-card features of Sec. 3.3 and Algorithm 1 are fully specified); data pass with synthetic substitutes; compute pass (one linear pass over transactions, the paper reports under 10 minutes for 3.2M transactions on a CPU server); scale pass (the heatmap outliers are per-card, so a few hundred thousand cards already show the effect). The expert-confirmed discoveries on bank data cannot be reproduced anywhere outside the institution.
- Result: PASS (reimplementation).
- Scores: value 24, centrality 25, headroom 18, scale invariance 12, fit 10. Total 89.
- Why: the method's marking step is manual today, and Sec. 3.3 states the plan to replace it with outlier detectors from Sec. 2. Measuring what those detectors miss is open.

## 2. McCatch: Scalable Microcluster Detection in Dimensional and Nondimensional Datasets

- Venue and year: ICDE 2024, pages 1407 to 1420 (DOI 10.1109/ICDE60146.2024.00116); arXiv 2403.08027.
- Authors: Braulio V. Sanchez Vinces (Universidade de Sao Paulo), Robson L. F. Cordeiro (Carnegie Mellon University), Christos Faloutsos (Carnegie Mellon University). Faloutsos is 3 of 3 (last).
- Open access: https://arxiv.org/abs/2403.08027
- Code: https://github.com/BraulioSanchez/McCatch at commit cdc4207cd02cfa0b968f7b4200a5990b4cbb38ce. No LICENSE, LICENSE.md, LICENSE.txt or COPYING file (all HTTP 404 on 2026-12-09), so the code is used only in private/ and the mechanism is reimplemented for public files.
- Data: the repository ships preprocessed benchmark files, including HTTP (222,027 rows, 3 features, 75 rows labelled 1, checked locally). The files carry no licence; HTTP derives from the KDD Cup 1999 network data.
- Gate: authorship pass; access pass; artifact pass for private use (Java on ELKI for vector data, C++ for metric data); data pass; compute fit pass with a risk (the pom.xml depends on a non-Maven-Central artifact dbs:elki:0.7.6 while the sources import the ELKI 0.8 package layout, and maven is not installed, so the jar has to be compiled with javac against the public ELKI 0.8.0 bundle; fallback is a separately implemented Python version); scale pass (the paper reports about 4 minutes for HTTP on a stock desktop).
- Result: PASS.
- Scores: value 22, centrality 20, headroom 14, scale invariance 14, fit 8. Total 78.
- Role: it is one of the detectors FraudGuess names as a future replacement for manual marking (Sec. 2 cites it among group-anomaly methods), and its HTTP result (AUROC 0.96, a 30-point microcluster of confirmed DoS back attacks, Sec. V-D) is the reproduction target.

## 3. CallMine: Fraud Detection and Visualization of Million-Scale Call Graphs

- Venue and year: CIKM 2023 (DOI 10.1145/3583780.3614662).
- Authors: Mirela T. Cazzolato, Saranya Vijayakumar, Meng-Chieh Lee, Catalina Vajiac, Namyong Park, Pedro Fidalgo, Agma J. M. Traina, Christos Faloutsos; Faloutsos 8 of 8 (last), Carnegie Mellon University (OpenAlex).
- Open access: https://dl.acm.org/doi/pdf/10.1145/3583780.3614662
- Code: https://github.com/mtcazzolato/callmine, MIT (LICENSE read).
- Data: the telecom call records are private; only a small synthetic sample ships with the repository.
- Gate: authorship pass; access pass; artifact pass; data partial (synthetic sample only); compute pass; scale fail for the paper's real-data claims.
- Result: PASS with limited data.
- Scores: value 18, centrality 12, headroom 10, scale invariance 8, fit 6. Total 54.

## 4. TgrApp: Anomaly Detection and Visualization of Large-Scale Call Graphs

- Venue and year: AAAI 2023, demonstration track (DOI 10.1609/aaai.v37i13.27062).
- Authors: Mirela T. Cazzolato and 9 others; Faloutsos 10 of 10 (last), Carnegie Mellon University (OpenAlex).
- Open access: https://ojs.aaai.org/index.php/AAAI/article/download/27062/26834
- Code: https://github.com/mtcazzolato/tgrapp, MIT (LICENSE read).
- Data: private phone-call graphs.
- Gate: authorship pass; access pass; artifact pass; data fail (no public call graph of the paper's kind); compute pass.
- Result: FAIL on data.
- Scores: value 14, centrality 8, headroom 8, scale invariance 8, fit 5. Total 43.

## 5. FraudFox: Adaptable Fraud Detection in the Real World

- Venue and year: arXiv 2603.13014 (March 2026).
- Authors: Matthew Butler (Amazon), Yi Fan (Amazon), Christos Faloutsos (Amazon and Carnegie Mellon University); 3 of 3 (last), per OpenAlex.
- Open access: https://arxiv.org/pdf/2603.13014
- Code and data: not located in this check; the PDF was not read.
- Gate: authorship pass; access pass; artifact unverified; data unverified (industry fraud data is likely private).
- Result: FAIL (artifact and data not verified).
- Scores: value 18, centrality 18, headroom 10, scale invariance 6, fit 6. Total 58.

## 6. CurvGAD (curvature-based graph anomaly detection, arXiv 2502.08605)

- Venue and year: ICML 2025 (PMLR v267).
- Authors: Karish Grover, Geoffrey J. Gordon, Christos Faloutsos; 3 of 3 (last). The repository LICENSE lists the same three names.
- Open access: https://arxiv.org/abs/2502.08605
- Code: https://github.com/karish-grover/curvgad, MIT (LICENSE read).
- Data: auto-downloaded graph anomaly benchmarks; per-dataset licences not checked.
- Gate: authorship pass; access pass; artifact pass; data partial; compute fit doubtful (curvature precomputation and GPU training on the large fraud graphs; the README was not re-read in this check).
- Result: FAIL on compute fit (not verified as CPU-feasible).
- Scores: value 20, centrality 12, headroom 10, scale invariance 6, fit 4. Total 52.

## 7. RoleMine: Mining Behavioral Patterns in Heterogeneous Call Graphs

- Venue and year: CIKM 2026 (DOI 10.1145/3799682.3840789).
- Authors: Koki Kawabata (The University of Osaka) and 5 others; Faloutsos 7 of 7 (last), Carnegie Mellon University (OpenAlex).
- Open access: listed as open through the DOI; PDF not read.
- Code and data: not located in this check; call-graph data in this line of work is private.
- Gate: authorship pass; artifact unverified; data likely fail.
- Result: FAIL (unverified artifact and data).
- Scores: value 16, centrality 12, headroom 8, scale invariance 6, fit 4. Total 46.

## 8. Prototype-Integrated Representation Learning for Novelty Detection

- Venue and year: IEEE TrustCom 2025 (DOI 10.1109/trustcom66490.2025.00108).
- Authors: Saranya Vijayakumar, Christos Faloutsos, Matt Fredrikson, all Carnegie Mellon University; Faloutsos 2 of 3 (OpenAlex).
- Open access: none found (OpenAlex reports no open-access URL).
- Gate: access fail.
- Result: FAIL.
- Scores: value 14, centrality 8, headroom 8, scale invariance 6, fit 4. Total 40.

## Chosen paper

Chosen: FRAUDGUESS (arXiv 2509.15493v2), with McCatch (ICDE 2024) as the runnable detector.

Why it won: his homepage lists it as an ongoing project, and it states its own next step: "we are currently doing manual detection of outliers and suspicious points in our heatmaps. In the near future, we plan to use some of the outlier detection methods in the background Section 2, like Isolation Forest, Gen2Out, etc." (Sec. 3.3). FraudGuess has no code and private data, so the reproducible anchor is McCatch, a microcluster detector from the same group that Sec. 2 lists among the candidate methods. McCatch's released Java code and HTTP data allow a headline number to be reproduced (AUROC 0.96 on 222,027 connections); the new result is a measurement, on synthetic transactions with planted lockstep bursts, of how many bursts each candidate detector misses in FraudGuess's own four-feature space. McCatch passed the gate, so no backup was needed.

Limits stated with the choice: FraudGuess's discoveries depend on private bank data and expert confirmation, which cannot be reproduced; any claim here is about detectors on synthetic data with known planted fraud, not about the bank's cards.
