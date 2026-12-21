# UI design contract: FraudGuess detector study

## Audience and job
A data-mining researcher who knows FraudGuess and McCatch, reading on a laptop. The page's one job: show how many planted fraud cards each detector that FraudGuess plans to use leaves outside its alert budget, beside the paper's own plan and our McCatch reproduction, and let the reader check any cell on a bench and download it. Main action: Compare the detectors.

## Route and engine
/ui Site mode on the Vite + TypeScript starter (not the taste engine for a company site, not Next.js). Site-mode overrides kept: no single-file infra, the system cursor, fonts self-hosted through @fontsource. The tasteskill kit (2.5.1, MIT) runs the page system: its system.css, motion.js, layout.css and one moment are copied into `public/assets` as plain files, the existing-project path of its GUIDE. Kind: tech (site-kind tech, page type product).

## Taste deal and what changed
- `taste.sh deal tech product "fraud detection"`: hero `photo`. Refused: a research study has no photograph of its subject, and the photo hero needs one. Dealt again with the UI material we do have (`deal.mjs --type software --kind tech --has ui`): hero `collage`, moment `cursor-spotlight`, grounds topglow, dots, ruled.
- Palette (`start.mjs deal --page product --trade fintech`): first `mint-pink-accounts`, accent #1f6b3a. Refused: the design registry put it at CIEDE2000 10.0 and 8.7 from two earlier sites, under the floor of 15. A grid search over hue, saturation and lightness against the registry found every earthy mid-tone at text contrast taken; ash rose #baa6a1 is free (16.4 from the nearest) and calm. Violet stays out.
- Type (first pairing dealt): Fraunces / Figtree, kept.
- Lists: nav `nav-centre`, close `close-type`, footer `footer-columns`, rhythm `dark-band`, buttons `solid`, mark `ring`.

## Token plan
| Name | Hex | Role |
|---|---|---|
| Paper | #fcfaf8 | page ground (60%) |
| Card stock | #f6f3f0 | surface bands, panels (30%) |
| Ink | #17130f | text, missed squares, the dark band |
| Ash rose | #baa6a1 | accent: the planned step, chart keys, interval dots, the hero frame tint (10%) |
| Rose brown | #6e5c57 | action: primary button fill, links, focus ring on light |
| Muted | #605a53 | labels, meta |

Dark grade (system setting): ground #17130f, surface #24201b, ink #fcfaf8, muted #aaa39d, action and accent #baa6a1 with ink labels. Contrast from `palette.py` (design/tokens/contrast.txt): body 17.75:1 both grades, muted 6.54 (light) and 7.42 (dark), action label on rose brown 6.05, ink on ash rose 7.97, focus ring 3.12 (light) and 7.97 (dark). Ash rose as text on paper is 2.23, so it never carries text on light; links use rose brown.

Type: Fraunces Variable for headings at weight 400, Figtree Variable for text, labels, figures and controls at 400 and 500. Two families, two weights. Sizes from the kit's scale (h1 64 / 40, h2 48 / 30, lead 20, body 16, small 14, label 13); in our own CSS only 13, 14, 16, 18 (chart labels, drawn 1:1 at the chart's own width), 20, 28 and 32.

Spacing: 8, 16, 24, 32, 48, 64, 96 in page CSS; the kit's own section rhythm (120 top, 72 bottom) is kit code.

## Layout concept
A lab notebook page that opens on the ledger: the question and the finding on the left five columns, the planted-card ledger window cut by an ash-rose frame on the right six, then exactly one screen per section at 1440x900 (one or two on a phone): the paper's plan, the reproduction, the primary simulator chart, the other cells, the case bench, the replicate comparison, what was replicated and extended, and the limits with the evidence chain, then the close.

```
+--------------------------------------------------------------+
| ring FraudGuess study    Paper Reproduction Study Limits [Compare] |
+------------------------+-------------------------------------+
| Question line          |  [ash-rose frame: ledger window     |
| H1 FraudGuess study:   |    IF 600/600   McCatch 44/600      |
| lead with 600 and 44   |    20x30 squares each               |
| [Compare] [Read plan]  |   saved-case card ]                 |
| control line           |                                     |
+------------------------+-------------------------------------+
| paper: text cols 1-5   | pipeline from col 7, marking step tinted |
| reproduction: rows 1-6 | microcluster panel from col 7       |
| DARK: h2, primary chart across the wrap (1 screen)           |
| DARK: other cells, 2 x 2 findings with still bar charts      |
| bench: cells list 1-6  | budget, A/B pickers, result, export |
| replicate comparison: controls, strip chart, readout          |
| replicated/extended: 3 disclosures 1-6 | check counts from 7 |
| limits: 3 disclosures 1-6 | evidence chain from 7            |
| close: h2, wide button, footer columns, two footer lines     |
```
Alignment: everything starts on the left line; every split's right column starts on column 7, never mirrored.

Revision after the first taste check (15 Dec): the two-screen study, bench and limits sections were split into one-screen sections, because the checker found content running past each section's screens at 1440 and 390. The replicate rows (a scrolled list of 30 bar rows) became one strip chart, the budget control became radio choices so the page keeps one button pair, and every disclosure opens by default so no section changes height after load.

## Signature
The planted-card ledger: the 600 planted cards of the primary cell (30 replicates of 20) as squares, filled ink when a detector leaves the card outside its top 1000 alerts. Drawn from `progress.jsonl` through data.json. Within a row, missed squares come first: the run record stores counts per replicate, not which card was missed, so the order inside a row is ours and says nothing about card identity.

## Critique of the first plan, then the revision
- The default for a results page is a big-number hero with a stat strip. Rejected: the ledger shows the 600 and the 44 as the cards themselves.
- Fraunces on warm off-white with a clay accent is AI-default look 1. Kept the dealt Fraunces but moved the ground to a cooler paper (#fcfaf8, not #F4F1EA), the accent to a grey ash rose instead of terracotta, and gave the one strong colour job to ink (missed cards).
- Identical cards (look 4): the four findings share one recipe but each carries a different still chart; the bench and the disclosures use no cards.
- Template chrome (look 5): no eyebrows, no middle dots, no arrows on links; the only arrow is the kit's on the primary button.
- First draft had a sparse study second screen and a bare disclosures screen; revised to add a still chart under each finding and the evidence chain beside the disclosures.

## Two directions for the first screen
A (kept): the dealt collage, ledger window in a tinted frame, words on five columns. B (own concept from the paper's object): a full-width four-feature heatmap with the planted MG-t cards drawn as one dark cluster, the h1 above it. B was not built: FraudGuess releases no heatmaps or data, so the heatmap would be our simulator dressed as the paper's figure, and it would show where cards sit, not what a detector misses. A shows the measured result. In the first delivery only A was rendered. Fix round 1 rendered B honestly as the AMENDMENT-2 flip chart at full width from data.json (private/scratch/stage14-r1/direction-b/b-1440.png, read at 1440x900). Kept A: B's four look-alike rows sit on top of each other at a miss rate near 1.000, and it drops the paper's question and planned step from the first screen, which A carries beside the measured ledger.

## Fix round 1 revision (15 Dec): the flip point leads the study half
The panel review and AMENDMENT-2 changed what the study half must say first, so the plan was revised before markup, on the same tokens, type and kit.
- New section `#flip` after the reproduction, on the paper ground: h2 "Flip point: MG-t cards at a 1% budget as batch payers grow", one paragraph from C18, a dot chart on eight columns and the flip-point rule on four (C19). The chart is the second signature, drawn from `results/amendment2/a2run1/analysis.json` through data.json: one column per batch-payer share (0, 1, 2, 5, 10%), McCatch as a filled dot in the action colour with its cluster interval in ash rose, Isolation Forest as an open ink ring, a dashed line where the verdict flips. Six budget radios (0.1% to 5% of the 20,020 cards) redraw it and its readout; the readout says the verdict at every share, so a tie reads as "both miss nearly all".
- The sealed primary keeps its chart but its heading and text name the setting: top 1000 is about 5% of the cohort (C2), with the tie-break range (C20).
- The other-cells band holds three findings (MG-$ at top 1000 and at 1%, positive-gap jitter at 1%, false alarms at top 100), each heading naming its budget. The group-size card was dropped to keep the band one screen; those cells stay on the bench.
- Hero: the lead adds the 5% scope and the batch-payer result; the saved-case card became the two McCatch rates at 1% (0.202 and 0.993).
- Checks and chain add AMENDMENT-2 (27 of 27 checks, 16 of 16 corruptions) and its clean rerun (405 of 405 score vectors, 0 differences; results/amendment2-rerun.json).
Critique of the revision against the defaults: a dot chart with a dashed threshold is close to a generic "before and after" graphic, so it carries no annotation beyond the word "flip", one hue for the detector the claim is about, and the Isolation Forest ring in plain ink; no gradient, no big-number tile. The rule sits in an open card like the findings so the page keeps one card style.

ASCII of the new section at 1440:
```
| h2 Flip point: MG-t cards at a 1% budget ...                 |
| paragraph (C18), 62ch                                          |
| budget radios 0.1% .. 5%            | h3 Flip-point rule        |
| key: McCatch dot, IF ring           | rule text (C19)           |
| dot chart, 5 share columns, flip    | readout for the budget    |
```

## Components and states
| Surface | Loading | Empty | Error | Success | Disabled |
|---|---|---|---|---|---|
| Bench | "Loading saved results", aria-busy | two identical detectors: "Pick two different detectors to compare them." | "The saved results could not be loaded. Check the connection and try again." with Retry | A and B sides, difference line | Download disabled while A equals B; Pause disabled unless playing |
| Replicate strip | under the same status | none (every case has replicates) | same error box | one column per replicate, readout line | n/a |
| Playback | n/a | n/a | n/a | steps once through the replicates, finite | hidden under reduced motion; pauses on a hidden tab |
| Flip chart | empty plot until the data loads (the bench status line says loading) | n/a (every share has 15 replicates) | readout: "The saved results could not be loaded, so the chart is empty. Use Retry in the case bench below." | dots, intervals, flip line, readout for the chosen budget | n/a |

Storage: one key, `fraudguess-bench-prefs`, read in try/catch, corrupt values fall back to defaults.

## Copy
Voice: technical-dry. Sentences 8 to 20 words, numbers with denominators, the setting named in every heading that carries a claim (simulator, top-1000 budget, MG-$ cards, nothing planted). No model-generated or scraped text is shown, so no redaction is needed.
- Primary CTA: "Compare the detectors". Secondary: "Read the paper's plan". Export: "Download the case record".
- Error: problem and the fix, with Retry.

## References used
1. tasteskill `references/layout-v4.md`, its description of figma.com and x.ai: one section per screen with the h2 top-aligned; informed the screen plan and the tile heights.
2. tasteskill `assets/layout/hero-collage.html`: the product window cut by its frame with one small card over it; informed the ledger window and the saved-case card.
3. The McCatch paper's microcluster result as the earlier reading stage recorded it (Sec. V-D text and Fig. 8): informed the 29 filled squares plus one dashed square.
4. The /ui `core/charts.md` templates: informed the primary chart's grid lines, tick labels and single highlight hue.
