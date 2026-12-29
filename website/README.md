# Website

The Vite site reads saved results from `public/data.json`. `build/project_data.py` checks the recorded validation gates and input hashes before writing that projection; `build/check_projection.py` checks it against the stored records. Neither runs the simulator or detectors.

From this directory:

```sh
npm ci
SITE_URL=https://harsh-fraudguess-detector-study.dhruv249983.chatgpt.site/ npm run build
npm run check
npm run preview
```

Preview serves on 127.0.0.1. Build output goes to `dist/`. `SITE_BASE` defaults to `./`; set `SITE_URL` to the actual publication address above. The configuration’s pages.dev fallback is an unreserved example.

After downloading a comparison, check it from the repository root with `python3 website/tools/check_export.py /path/to/case.json`. Counts and rates are checked against saved progress; interval fields are compared with saved analysis, not independently resampled.

`public/assets/` contains the original interface kit. Font, icon and kit notices remain in `THIRD_PARTY_NOTICES.md`. The published batch-mixture wording is explained in `PUBLICATION_CLARIFICATIONS.md`; original data and scientific code are unchanged.
