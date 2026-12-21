# Baseline fidelity: McCatch on HTTP

Reported, Ours and Tolerance were written on 2026-12-09 before the baseline ran. Verdict was added after the run.

## Reported

- Paper: Sanchez Vinces, Cordeiro, Faloutsos, "McCatch: Scalable Microcluster Detection in Dimensional and Nondimensional Datasets", ICDE 2024 (arXiv 2403.08027v1).
- Sec. V-D, practical use on HTTP: "AUROC is 0.96", and McCatch detects "a 30-points mc of confirmed 'DoS back' attacks".
- Table III: HTTP has 222,027 points, 3 features, 0.03% outliers. Table VI: McCatch takes 4 minutes on HTTP on the authors' desktop.
- Defaults (Sec. IV and the released run script): a = 15, b = 0.1, c = 0.1.

## Ours

- Code: the authors' Java implementation (McCatch.java, NCSJ.java, CSJ.java, RStarTreeIndex2.java) at commit cdc4207cd02cfa0b968f7b4200a5990b4cbb38ce, unchanged, kept in private/ because the repository has no licence file.
- Build difference: the released pom.xml asks for dbs:elki:0.7.6, which is not on Maven Central, while the sources import the ELKI 0.8 package layout. We compile the four files with javac (Corretto 25.0.4, --release 11) against the ELKI 0.8.0 modules from Maven Central plus commons-lang3 3.9, commons-math3 3.6.1, fastutil 8.5.4 and fastutil-core 8.5.4. Every jar's sha1 matched the Maven Central .sha1 file.
- Data: the released http_preprocessed.csv (222,027 rows, 75 rows labelled 1, sha256 37a3fd54a4796b8e30c1096a0767159d96f6511c4571f1a6d5bce237a515f0e7), the label column passed as -parser.labelIndices 3, as in the released mccatch_q1.sh.
- Same parameters as the paper: a = 15, b = 0.1, c = 0.1. We use -mccatch.output 0 (microcluster membership plus per-point scores) instead of 2 (scores only) so the microcluster claim can be checked; the scores do not depend on this flag.
- Evaluation: ELKI's own AUROC from its "Evaluation of Ranking" output, and a second AUROC from scikit-learn roc_auc_score on the written per-point scores (ties averaged). Hardware: Apple M4 Pro, 48 GB, Java heap 16 GB.
- Scope: HTTP is the baseline reproduction only. It is not part of the extension's evaluation cohort (synthetic transactions, PROTOCOL.md), so running it in full does not expose any sealed data.

## Tolerance

- AUROC: reproduced if ELKI's AUROC lies in [0.95, 0.97], that is the paper's two-decimal 0.96 plus or minus one unit in the last place. Outside that range is a discrepancy that must be explained before the extension depends on McCatch.
- The two AUROC computations must agree within 0.005; a larger gap means tie handling matters and both are reported.
- Microcluster: reproduced if McCatch returns one nonsingleton microcluster with 28 to 32 members, at least 90% of them labelled 1. The released plotting script selects a 29-member cluster while the text says 30, so 29 and 30 both count as a match; we report the size we find and do not force 30.
- Runtime is reported but is not a fidelity criterion (different hardware).

## Verdict

Within tolerance (actual local execution, run results/baseline/run1/, 2026-12-09; receipt results/baseline/run1/receipt.json.gz).

- AUROC: ELKI 0.95978, scikit-learn with ties averaged 0.95978 (agree to 1e-15). The paper's 0.96 is the two-decimal rounding of this value. All 222,027 points received a score; there are only 15 distinct score values, so ties are heavy, but both computations average them the same way.
- Microcluster: McCatch returns 11 nonsingleton microclusters. One has 29 members, all 29 labelled 1. That matches the released plotting script (which selects the 29-member cluster) and is within our 28 to 32 tolerance; the paper's text says 30. The preprocessed file carries only a 0/1 label, so we cannot confirm from it that the 29 are 'DoS back' attacks.
- Other counts: 845 microclusters in total (singletons included), 1,091 points flagged, 72 of the 75 labelled points among them. A 199-member microcluster holds 3 labelled points.
- Runtime: 140 s of McCatch time (163 s wall) on a machine shared with other jobs, against 4 minutes in the paper's Table VI.
- Decision: the ELKI 0.8.0 build reproduces the paper's HTTP result, so the extension uses this build unchanged.
