# Third-party notices

## tasteskill 2.5.1 (MIT)

The site's page system, motion layer, collage hero layout and cursor-spotlight moment come from tasteskill 2.5.1 by Leonxlnx (github.com/Leonxlnx/taste-skill), MIT licence, copied unchanged from the vendored release. The licence text ships beside the files as `website/public/assets/LICENSE.txt`. These files are verbatim copies and are not edited:

- `website/public/assets/backgrounds/backgrounds.css`
- `website/public/assets/backgrounds/backgrounds.js`
- `website/public/assets/icons/icon.css`
- `website/public/assets/layout/layout.css`
- `website/public/assets/layout/layout.js`
- `website/public/assets/moments/cursor-spotlight/moment.css`
- `website/public/assets/moments/cursor-spotlight/moment.js`
- `website/public/assets/moments/lib.js`
- `website/public/assets/moments/moments.js`
- `website/public/assets/motion/motion.css`
- `website/public/assets/motion/motion.js`
- `website/public/assets/system.css`
- `website/public/assets/system.js`
- `website/public/assets/ui/base.css`
- `website/public/assets/ui/cards.css`
- `website/public/assets/ui/ui.js`

`system.css` and `layout/layout.css` are also passed through the Vite build, which minifies them into the page's one stylesheet; the source files stay unchanged.

## unslop (CC BY 4.0)

The site's final design review followed the unslop method and its references (`GUIDE.md`, `references/signs.md`, `references/tokens.md`) by Damir Sokolovsky (@heydamir), github.com/heydamir/unslop, licensed CC BY 4.0. No unslop code or text ships in the site; the review record is `website/UNSLOP_REVIEW.md`.

## Fonts (SIL Open Font License 1.1)

- Fraunces Variable, through `@fontsource-variable/fraunces` 5.3.1, SIL Open Font License 1.1.
- Figtree Variable, through `@fontsource-variable/figtree` 5.3.1, SIL Open Font License 1.1.

Both are self-hosted from the npm packages; no runtime font service is called.

## Icons (ISC)

Icon path data in `website/src/icons.ts` comes from Lucide (lucide-static 1.68.0), ISC licence, fetched with the /ui icon tool.

## Not redistributed

McCatch (github.com/BraulioSanchez/McCatch) has no licence file. Its code is used only on this laptop under `private/` and is not part of any public file or of the site.

## Python packages

The study code runs on numpy, scipy, scikit-learn, pyod and pandas, installed from PyPI at setup and not shipped; their licences are listed in `DATA_AND_LICENSES.md`.
