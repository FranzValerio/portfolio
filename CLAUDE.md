# Portfolio — context for Claude

Personal portfolio for a data analyst / ML engineer who is getting into cloud and backend.
Goal: show what the owner can build, through projects with live dashboards and demos.

## Stack
- Astro (static output, `output: 'static'`), plain CSS in `src/styles/global.css` (dark theme).
- Hosted on AWS Amplify (newer "Gen 3" hosting), region us-east-2, deploys on every push to `main`
  (GitHub repo FranzValerio/portfolio). Build: `npm ci` then `npm run build`, output directory `dist`.
  Amplify first expected an Astro SSR adapter output (`.omega/.amplify`); fixed by setting the output
  directory to `dist` in the Amplify console. The site is fully static: do not add an SSR adapter.
- Node via nvm (LTS). Python 3 in `.venv` for data scripts.

## Layout
- `src/site.config.ts` — name, tagline, links, skills.
- `src/content/projects/*.md` — one Markdown file per project (schema in `src/content.config.ts`).
- `src/pages/projects/[id].astro` — project detail page; interactive demos are mapped by project id
  in the `demos` object at the top.
- `src/components/F1Telemetry.astro` — ECharts lap comparison (track map, stats table,
  speed/throttle/brake/gap panels). Reads `/data/f1/index.json` and the files it lists.
- `scripts/f1/export_telemetry.py` — FastF1 export; writes `public/data/f1/<id>.json` and updates
  `index.json`. Usage in `scripts/f1/README.md`. FastF1 3.10 has no `utils.delta_time`; the gap is
  computed from each lap's elapsed time vs distance.

## Projects (planned order)
1. F1 telemetry & race pace (FastF1, OpenF1, Jolpica). In progress. Next: stint pace / tyre wear,
   lap-time model for pit windows.
2. Mexico electricity prices (CENACE PML, MDA vs MTR) with EventBridge -> Lambda -> S3 daily pipeline,
   plus a day-ahead price forecast.
3. Music genre classifier (FMA dataset, librosa, small CNN served from Lambda + API Gateway).
   Spotify's audio-features/recommendations endpoints are closed to new apps since Nov 2024: don't use them.

## Chart conventions
- Two-driver colors: `#338ced` (faster / reference driver) and `#e76624`; neutral `#98a2ad` for derived lines.
- Thin lines (2px), recessive grid, a legend or direct labels, hover tooltips on every chart.
