# Taste review: FraudGuess detector study site

## Fix round 1 (15 Dec): rebuild from the 27-claim claims.json

Final gate line on the fix-round page (build armed with --new after the last fix, dist/index.html, --root dist, kind tech, category "FraudGuess reproduction study", primary "Compare the detectors"): GATE: PASS (2 waivers, 27 WARN).

Restart after the network outage (15 Dec, about 10:35 to 11:10): the AMENDMENT-2 clean rerun had matched, so the checks row now reads "405 of 405 score vectors, 0 differences" and the evidence chain moves it from Unrun to Clean rerun (C14, C27). The flip chart's low value label moved to the left of its dot, because at 1440 and 390 it crossed the dashed flip line. Direction B was rendered for the record (UI-SPEC.md). Two gate builds this restart, each GATE: PASS on round 1.

Stated, not fixed: the gate checks 1440 and 390 only. A standalone full check (taste-check, 5 widths, stopped by its 600 s timeout before the layout, shot and perf steps) also listed 22 FAIL at 820 and 22 at 768: sections taller than one tablet screen (flip, cells, bench, replicates, checks, close), empty rows of 36% to 40% in the replicate and limits sections, the bench selects and mini-bar labels touching their container edge, and the hero note spilling its panel. The QA tablet and 200% text shots were read: no overlap or clipped text, only tall sections with empty space at the foot.

What changed and why: the panel review asked for budgets as fractions of the 20,020-card cohort, tie bounds, positive-gap jitter, the narrowed false-alarm and masking wording and the AMENDMENT-2 flip point as the lead new result. The page gained the `#flip` section (dot chart per batch-payer share with six budget radios and the flip-point rule), the sealed primary now names its 5% operating point and tie-break range, the other-cells band holds three findings with their budgets in the headings, the checks name the second implementation and the AMENDMENT-2 clean rerun (matched, 0 differences; at the first fix-round build it had not finished, and the row was updated once results/amendment2-rerun.json showed matched), and the Gen2Out reason follows C17.

How the gate was reached on this round:
- Full check (5 widths) on the first rebuild: 87 FAIL; at 1440 they were content past the section foot (flip, study, cells), the hero card spilling its panel, the flip readout off the column lines, the hero control line in muted grey under 7:1, a chart key reading as a caption, and a rule heading that named no thing. Fixes: shorter copy, the group-size card moved to the bench (three findings instead of four), the readout under a hairline in the rule card, the key above the chart, the control line cut from the hero, the source line in ink.
- Gate build 1: round 1 FAIL 5 (flip split off the shared column line, h1 fill test, hero 13 px past the fold at 390), round 2 PASS. Gate build 2 (after small fixes): round 1 FAIL 4, all from a nowrap span inside a flex `dt` on the phone; removed; round 3 PASS. Gate build 3 (armed after the last copy fix, hero lead shortened for the mobile LCP): see the line above.

Waivers (2 of at most 5):
- row-lines on `section#top .hero__art`: kept from the first delivery (the collage hero's window is cut by its frame by design).
- hero-lines on `section.hero h1`: the h1 is final (44 characters) and sets in 3 lines at 1440; the check fills it to the collage hero's 48-character maxChars, and its own fix text allows a waiver when the h1 is final and fits.

Warnings kept (27 on the last full PASS run), the ones that touch research-site needs: copy-footer-signoff (the required "Built by Harsh Kashyap with Claude Code assistance." line); copy-length and text-only on the limits sections (limits, intervals, sources and the evidence labels must sit beside the numbers they limit); copy-headings on "Flip-point rule for real card data" (it names the rule, which is the section's object); no-visual on `#flip` (the chart is SVG drawn from data, which the coverage count does not see as a picture); nav-labels and nav-current (four nav words for the page's halves); action-repeat (nav and hero buttons share the main action); section-gaps, section-air, one-section, row-lines, split-pair and container-edges WARNs at 820 to 390 on the bench and checks, left after the fail rounds.

Shots read against GUIDE.md section 5 this round: shots/1440.png and 390.png tiles, the .site-verify contact sheet and the desktop-light, desktop-dark and mobile-light section shots of `#top`, `#flip`, `#cells` and `#checks`. Every claim sits under a heading that names its setting (flip point at a 1% budget, sealed primary at top 1000, MG-$ at top 1000 and at 1%, jitter at 1%, false alarms at top 100).

## First delivery (15 Dec, before the panel review)

Final gate line, on the final build (dist/index.html, --root dist, kind tech, category "FraudGuess reproduction study", primary "Compare the detectors"), 15 Dec:

GATE: PASS

## How the gate was reached
- First full check on the restarted build (15 Dec): copy-lint 0 FAIL and 3 WARN; consistency 156 FAIL at five widths, mostly content running past its sections' screens, a scrolled replicate list, holes on the phone, uneven split lines, and a primary-button focus ring drawn in the button's own label colour (1:1 against the page). Layout check and perf.mjs: no FAIL.
- Fixes: study, bench and limits split into one-screen sections; the replicate list became one strip chart; budget radios in place of a second button style; disclosures open by default; the chart drawn at its own width (labels above rows under 640 px); phone sections given two screens (`--hm: 2`) where the stacked content needs them, with their last block stretched to the foot; the focus ring set to the action colour; the footer columns on all 12 grid columns.
- Gate build 1: round 1 FAIL 2, round 2 FAIL 1, round 3 OPEN 2. The two open FAILs came from my own change between rounds 2 and 3 (passing `motion.css` through the build hid it from the motion-layer check, and a paper column at span 6 ended 3 px off the split line). Both were fixed: `motion.css` is again a plain link, placed after the bundled kit CSS; the paper text column is span 5.
- Gate build 2 (armed with `--new`): round 1 PASS. A later fix (the page's own colour and font tokens were being overridden by the bundled kit defaults, so verify warned "system-ui") changed the page, so a third build was armed and gated: round 1 PASS, the line above.

## Waiver (1 of at most 5)
- row-lines on `section#top .hero__art`: the collage hero from the kit's own `layout.css` cuts its window at the frame's right and bottom edges by design (`--ly-cut`); the ledger window is that piece, not a carousel, and every ledger square a reader needs sits inside the cut room.

## Warnings kept, with the reason
23 WARN, none blocking. The ones that touch research-site needs:
- copy-footer-signoff: "Built by Harsh Kashyap with Claude Code assistance." is a required footer line in the package standard.
- copy-stat-strip ("40 of 40 / 33 of 33 / ..."): the check counts are the validation record; each sits on a row that names what it counts.
- copy-length (87 words a screen against about 80): limits, intervals, sources and the evidence labels must be stated on the page next to the numbers they limit.
- text-only on the replicated-and-extended section: it holds the required disclosures and the check counts.
- nav-labels and nav-current: the four nav words name the page's halves; a scroll-tracking nav was left out to keep the script small.
- action-repeat: the nav button and the hero button carry the same main action, as the kit's nav pattern does.
- cta on four phone sections over 1.5 screens: the main action sits in the hero, the nav menu and the close; repeating it in the disclosures would compete with the bench.
- section-gaps at 1440 and 390 between 118 and 341 px around a median near 200 px, the spill of the saved-case card past its window (inside the held hero), one proximity at 390 and 37% empty rows in the phone footer: layout, left as they are after three rounds.
- Kept from copy-lint on the first check: three contrast frames (", not the institution's data" and two more) stay, because the limit is the point of those sentences.

## The deal and what it became
Kind tech (site-kind tech, page type product). Hero collage (dealt with `--type software --kind tech --has ui`), palette ash rose #baa6a1 on paper #fcfaf8 with rose brown #6e5c57 for actions (the dealt fintech green was too close to earlier entries in the design registry), Fraunces with Figtree, nav-centre, close-type, footer-columns, dark-band rhythm, solid buttons, ring mark, one moment (cursor-spotlight on the hero frame). Direction B (a full-width heatmap hero) stays a sketch, as UI-SPEC.md says: the paper releases no heatmaps, so it would dress the simulator up as the paper's figure.

## Shots read against GUIDE.md section 5
shots/1440.png and shots/390.png (and the tiles), the .site-verify contact sheet and section shots, and the QA phone, tablet and enlarged-text shots. First screen: the question, the h1 with the category, the finding with denominators, the control line and the saved case; every section one screen at 1440 and one or two at 390; edges on the wrap and on column 7; every chart draws in light and dark; no caption under any picture (the chart's interval line moved into the section's text, the microcluster key is a legend with swatches).

## Not covered here
The gate's Chrome checks run on a CPU renderer; colour on a real phone screen was not seen. A spoken screen-reader session was not run.
