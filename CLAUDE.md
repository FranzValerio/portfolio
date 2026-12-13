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
  speed/throttle/brake/gap panels) with season/GP/session/driver pickers and CSV downloads. Reads
  `site.f1DataUrl` (CloudFront) in production and local `.f1-data/` under `npm run dev`.
- `scripts/f1/export_telemetry.py` — exports whole seasons from OpenF1 to `.f1-data/` (gitignored,
  resumable; raw responses cached in `.openf1-cache/`). Layout and usage in `scripts/f1/README.md`.
- `scripts/f1/upload.sh` — syncs `.f1-data/` to S3. `infra/f1-data.yaml` — CloudFormation stack
  `portfolio-f1-data` (private bucket + CloudFront).
- F1 source is OpenF1, not FastF1: since late 2026 F1's archive returns 401 without an F1 subscription
  login. OpenF1 is CC BY-NC-SA 4.0 (keep attribution, non-commercial), 30 requests/minute, 2023 onwards.

## Projects (planned order)
1. F1 telemetry & race pace (OpenF1). In progress. Next: stint pace / tyre wear,
   lap-time model for pit windows.
2. Mexico electricity prices (CENACE PML, MDA vs MTR) with EventBridge -> Lambda -> S3 daily pipeline,
   plus a day-ahead price forecast.
3. Music genre classifier (FMA dataset, librosa, small CNN served from Lambda + API Gateway).
   Spotify's audio-features/recommendations endpoints are closed to new apps since Nov 2024: don't use them.

## Status (update at the end of each session)
- 2026-12-04: Restored site files lost when moving from the web session; added .gitignore and untracked
  node_modules/.astro. Pushed cfb2900 (F1 demo). Amplify deploy of that commit not yet verified.
- 2026-12-13: Moved F1 data to OpenF1 + S3/CloudFront (stack `portfolio-f1-data`, us-east-2) and pushed.
  Only part of 2025 was uploaded at that point; the export was still running. New data needs only
  `scripts/f1/upload.sh`, not a push. Test CORS in a real browser: curl does not send Chrome's headers.
- Next up: upload the rest of 2025. Then F1 stint pace / tyre wear (`laps.json` already has compound,
  tyre age and stint for every lap).

## Chart conventions
- Two-driver colors: `#338ced` (faster / reference driver) and `#e76624`; neutral `#98a2ad` for derived lines.
- Thin lines (2px), recessive grid, a legend or direct labels, hover tooltips on every chart.
