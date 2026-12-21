# Unslop review: FraudGuess detector study site

## Fix round 1 (15 Dec): polish mode on the rebuilt page

The audit of the rebuilt page found light slop only (signs.md): no gradients, glows, emoji, badges or tracked capitals; the new risks were a crowded dot chart, a caption-like key under it and a muted body line. So this round ran polish mode: same direction, palette, type and layout, fixes only where the audit found something.

Direction (five lines, unchanged): a lab notebook for a fraud-detection paper; warm paper and ink with one ash-rose accent and rose brown for actions; Fraunces 400 headings and Figtree 400/500 text with tabular figures; the study's own objects only (ledger, microcluster, miss-rate chart, flip chart, replicate strip); technical and dry, the setting named in every heading.

The nine passes on the new and changed parts:
1. Spacing: the flip chart, key and readout on 8/16/24 steps; findings minis 16 px between rows at 1440, 8 px on phones.
2. Colour: McCatch in the action colour, its interval in the accent, Isolation Forest as an ink ring; no new hue. The hero control line and paper source line moved from muted (6.54:1) to ink.
3. Icons: none added; Lucide only.
4. Copy: every new heading names its setting; "Masking ... is not needed" in place of "so this is not masking"; Isolation Forest's false alarms stated as about the base rate; Gen2Out's reason per C17; /humanizer (doc) pass on the new copy, factcheck: all facts preserved.
5. Type: the chart draws text 1:1 at 14 and 16 px; no new sizes or weights.
6. Layout: the flip split on column 7 like every other split; three findings at four columns each so the band stays one screen.
7. Details: one number format (three decimals for rates, thousands separators); AMENDMENT-2 kept on one line from 640 px up.
8. Visuals: the flip chart is the second data visual (from analysis.json, not decoration); the key sits above it so nothing reads as a caption.
9. Motion: none added; the budget radios redraw the chart without animation.

Slop check (app/slop_check.md), round 1 on the .site-verify and qa screenshots of this build:
| Tell | Type | Score | Note |
|---|---|---|---|
| T1 no concept | B | 9 | Ledger and flip chart come from this study's run records |
| T2 AI palette | B | 9 | Warm paper with a serif, but grey ash rose and ink, no terracotta |
| T3 effects instead of design | B | 10 | None |
| T4 accent sprawl | M | 9 | Accent on intervals, the planned step and chart keys only |
| T5 weak hierarchy | B | 9 | One largest thing per screen (h1 and ledger, each chart, bench result) |
| T6 card kit | M | 8 | Three findings share one open-card recipe, each with its own bars |
| T7 template layout | B | 9 | No greeting, no stat-strip hero |
| T8 spacing drift | M | 8 | Section gaps still vary at 820 to 390 (taste WARN) |
| T9 type noise | M | 9 | Scale sizes, two weights |
| T10 icon mess | M | 9 | One Lucide set |
| T11 shape without a rule | m | 9 | Kit radius scale |
| T12 template copy | M | 9 | Plain, numbers with denominators; required footer line |
| T13 platform misses | B | 9 | Controls 44 px; phone layout one column |
| T14 stock illustration | M | 10 | None |
| T15 decorative data | M | 9 | Every chart answers its heading; one highlight hue |
| T16 happy path only | M | 9 | Loading, error with Retry (flip readout says so too), empty, disabled, reduced motion, 404 |
| T17 motion for its own sake | m | 9 | One entrance, one moment, user-started playback |
| T18 low contrast | B | 9 | Declared pairs pass in both themes; muted body lines moved to ink |

Verdict: PASS (every tell 8 or more, no B tell under 8). One round.

Self-check rows: readout capped at 75ch; rule text in a six-column card; type floor 14 px in charts; hover is a bonus (the radios work by keyboard and click); flip chart states: loading (empty plot, bench status), error (readout message), success; 200% and 250% text shots from QA read without overlap.

Final lines (after the last fix, in this order):
- slop_scan.py website/src website/index.html: `0 signs (0 gating *)`
- verify.mjs: `[verify] PASS: 0 failures, 0 warnings` (Lighthouse mobile 99, desktop 100; SEO 66 because the page is noindex until Harsh publishes it, so the floor is 60 and the indexing finding stays)
- taste gate: `GATE: PASS`
- toolkit QA: `QA PASS: 43 passed, 0 failed`

Restart round (after the network outage): two fixes, re-scored. The stale rerun row and chain step (T12 template copy, T16 states stay 9; the copy is now true to results/amendment2-rerun.json) and the flip label crossing the flip line (T15 decorative data and T13 platform misses re-scored 9). Every other tell re-read on the new .site-verify and qa shots: unchanged. Verdict still PASS. The /humanizer pass covered the fix-round copy; the two new strings are count rows ("405 of 405 score vectors, 0 differences" and the chain step) with no prose to humanize.

## First delivery (15 Dec, before the panel review)

Method: unslop by Damir Sokolovsky (@heydamir), CC BY 4.0 (GUIDE.md, references/signs.md, references/tokens.md), with /ui app/slop_check.md for the scores and core/self-check.md for the judgement rows. Screens scored: the final .site-verify shots (desktop light and dark, tablet, phone, every section) and the final qa/screenshots (desktop, tablet, phone, enlarged text, bench steps, 404).

## Direction (five lines)
1. World: a lab notebook for a fraud-detection paper: ledgers, counts, intervals, the analyst's marking step.
2. Palette: warm paper and ink with one ash-rose accent for the planned step and the chart keys; rose brown carries actions; no hue gradients.
3. Type: Fraunces for headings at 400, Figtree for text and figures at 400 and 500, tabular figures for every number.
4. Visual: the study's own objects only: the planted-card ledger, the microcluster squares, the miss-rate chart, the replicate strip.
5. Voice: technical and dry, numbers with denominators, the setting named in every heading that carries a claim.

## The nine passes
1. Spacing: page CSS uses 4, 8, 16, 24, 32, 48 (and the kit's section padding). Fixed in this stage: choice rows lost their 16 px inset so text starts on the column line; bench side gap 24 to 16 so the export fits its screen; phone two-screen sections stretch their last block to the foot instead of leaving a hole.
2. Colour: one tinted neutral ramp, three text roles (ink, muted, action), one accent. No gradients, glows or coloured shadows. Contrast from palette.py and qa/contrast.txt: body 17.75:1, muted 6.54 and 7.42, action label 6.05, focus ring 3.12 and 7.97. Fixed: the primary-button focus ring was drawn in the label colour (1:1); it now uses the action colour.
3. Icons: Lucide only (ISC), one stroke and size, no emoji. The five pipeline icons sit in circles inside one figure; no other icon-in-circle use.
4. Copy: no exclamation marks, no hype, sentence case, buttons a verb and an object ("Compare the detectors", "Download the case record"). Fixed: h1 now names the category ("FraudGuess study: fraud cards detectors miss"); "honest cards" became "cards" or "non-fraud" wording; headings name a thing; the replicate readout states both counts with the denominator.
5. Type: two families, two weights, no tracked capitals, no italic. Fixed: one h3 size across the page (the findings override was removed); chart text drawn 1:1 at 18 px and 14 px instead of scaling with the viewBox.
6. Layout: asymmetric split hero with the ledger window at full height; every later section one screen at 1440x900, one or two at 390; every split's right column on column 7. Fixed: the study, bench and limits sections split, the paper text column at span 5.
7. Details: kit radius scale (8, 12, 16 plus the frame), nested radii from the kit; numbers in one format with thousands separators (the null-block bars now print 1,024 of 1,500).
8. Visuals: no decoration. The replicate list of 30 bar rows became one strip chart with a legend above it, so no caption sits under any visual; the microcluster key is a two-swatch legend.
9. Motion: one hero entrance from the kit, one dealt moment (cursor-spotlight), hover from the kit's motion layer; playback is started by the reader, finite, pausable, hidden under reduced motion and paused on a hidden tab.

## Slop check (round 1 after the passes; one round was enough)
| Tell | Type | Score | Note |
|---|---|---|---|
| T1 no concept | B | 9 | The ledger, microcluster and strip come from the run record; swapping the name would not fit another site |
| T2 AI palette | B | 9 | Warm paper with a serif is near look 1; the accent is a grey ash rose, not terracotta, and ink carries the strong colour job |
| T3 effects instead of design | B | 10 | None |
| T4 accent sprawl | M | 9 | Accent on the planned step, chart keys and interval dots only |
| T5 weak hierarchy | B | 9 | Each screen has one largest thing: h1 and ledger, chart, bench result |
| T6 card kit | M | 8 | Four finding cards share one recipe, each with a different still chart |
| T7 template layout | B | 9 | No greeting, no stat strip hero |
| T8 spacing drift | M | 8 | Section gaps vary 118 to 341 px (taste WARN) |
| T9 type noise | M | 9 | Sizes 13 to 64 from the scale, two weights |
| T10 icon mess | M | 9 | One Lucide set |
| T11 shape without a rule | m | 9 | Kit radius scale |
| T12 template copy | M | 9 | Plain, specific; the footer sign-off line is required by the package |
| T13 platform misses | B | 9 | Controls 44 px on phones; one wrapped "600 of / 600 missed" label on the phone bench |
| T14 stock illustration | M | 10 | None |
| T15 decorative data | M | 9 | Every chart answers a question named in its heading; one highlight hue |
| T16 happy path only | M | 9 | Loading, error with Retry, empty (same detector twice), disabled export, reduced motion, 404 all shown in QA |
| T17 motion for its own sake | m | 9 | One entrance, one moment, user-started playback |
| T18 low contrast | B | 9 | Measured: all declared pairs pass in both themes (qa/contrast.txt) |

Verdict: PASS (every tell 8 or more, no B tell under 8).

## Self-check judgement rows
- Reading measure: text blocks cap at 62ch (.measure, disclosures) and 75ch (readout); the findings paragraphs run about 75ch in span 6.
- Type floor: headings keep the kit's margins; display text at most 64 px; no letter spacing below -0.028em (display only).
- Hover is a bonus: hover effects are the kit's motion layer; nothing is reachable only by hover.
- UI states: idle, focus, disabled (export, pause), loading, error with Retry, empty, success, reduced motion; checked by QA steps.
- Edge cases: long labels wrap; one-replicate cells (groups of 1, 30 replicates of 1) draw in the strip; 200% and 250% text shots read without overlap; keyboard reaches every control (QA focus order, at least 8 stops); reduced motion hides playback.

## Final lines (after the last fix, in this order)
- slop_scan.py website/src website/index.html: `0 signs (0 gating *)`
- verify.mjs: `[verify] PASS: 0 failures, 0 warnings` (Lighthouse mobile 99, desktop 100; SEO 66 because the page is noindex until Harsh publishes it, so the SEO floor was set to 60 and the indexing finding stays)
- taste gate: `GATE: PASS`
- toolkit QA: `QA PASS: 42 passed, 0 failed`

## Not done here
- The /humanizer skill itself was not invoked on the site copy in this stage; the copy was read against its rules by hand. Command for the next stage: run /humanizer on the copy in website/index.html and website/src/bench.ts, keeping every number.
- Residual seen in the shots, not fixed: on a 390 px phone the A side of the bench result wraps "600 of" above "600 missed".
