# website

Static page for the study, built with Vite. It reads only `public/data.json`, which `build/project_data.py` writes from validated results (it fails if a validation did not pass or an input hash changed).

- `npm ci`, then `npm run build` (writes `dist/`), `npm run check` (projection check against `results/`), `npm run preview` (127.0.0.1 only).
- `SITE_BASE`: base path the host serves the site under (default `./`). `SITE_URL`: absolute address for og:image, canonical and sitemap (default `https://fraudguess-detector-study.pages.dev/`, a proposed name, not reserved).
- `tools/check_export.py <file>`: recomputes an exported comparison from the projected data.
- `public/assets/`: the tasteskill 2.5.1 kit, verbatim (MIT, see `THIRD_PARTY_NOTICES.md`).
- `UI-SPEC.md`, `TASTE_REVIEW.md`, `UNSLOP_REVIEW.md`: design and review records.
