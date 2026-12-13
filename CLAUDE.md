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
- `src/site.config.ts` — name, tagline, links, skills, `f1DataUrl` (CloudFront address, no trailing slash or space).
- `src/content/projects/*.md` — one Markdown file per project (schema in `src/content.config.ts`).
- `src/pages/projects/[id].astro` — project detail page; interactive demos are mapped by project id
  in the `demos` object at the top.
- `src/components/F1Telemetry.astro` — ECharts lap comparison (track map, stats table,
  speed/throttle/brake/gap panels) with season/GP/session/driver pickers and CSV downloads. Reads
  `site.f1DataUrl` (CloudFront) in production and local `.f1-data/` under `npm run dev`.
- `scripts/f1/` — `export_telemetry.py` (OpenF1 -> `.f1-data/`) and `upload.sh` (`.f1-data/` -> S3).
- `infra/f1-data.yaml` — CloudFormation stack `portfolio-f1-data` in us-east-2 (private bucket + CloudFront).

## F1 data
- Flow: OpenF1 -> `.f1-data/` -> S3 -> CloudFront -> browser. Static JSON, no server: the browser fetches
  the two chosen drivers' files and computes the gap. Commands and file layout: `scripts/f1/README.md`.
- New data needs only `scripts/f1/upload.sh` (after `aws login`), not a push; `index.json` is cached 5 min.
- The export is resumable: finished sessions are skipped and raw responses are cached in `.openf1-cache/`.
  `--force` re-exports from that cache. A full season takes about 3 hours (30 requests/minute).
- Source is OpenF1, not FastF1: as of 2026-12 F1's archive returns 401 without an F1 subscription login.
  OpenF1 covers 2023 onwards and is CC BY-NC-SA 4.0: keep the attribution on the page, non-commercial only.
- Telemetry is stored only for each driver's fastest lap per session; `laps.json` has times, sectors, compound,
  tyre age and stint for every lap. It has no track status or safety car flag, needed for clean race pace.
- Laps are stretched per sector to a common length, so gaps match official times at the sector lines and are
  estimates in between. Deleted laps are excluded using race control messages. Drivers with holes in their
  telemetry are left out of that session's comparison.
- CORS: do not use the AWS managed SimpleCORS policy. It drops the header when a request has extra headers,
  and Chrome always sends `priority`. Test CORS in a real browser, not only with curl.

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
- 2026-12-13: Moved F1 data to OpenF1 + S3/CloudFront, added season/GP/session/driver pickers and CSV
  downloads. Stack deployed; pushed b71a245. Production build tested in Chrome against CloudFront.
  Not verified: the Amplify deploy of b71a245 (the AWS CLI login shows no Amplify app in us-east-2, so the
  site may be in another account).
  2025 exported: 118 of 120 sessions. The other two are gaps in OpenF1, not bugs: Azerbaijan qualifying (no
  laps) and Mexico City FP1 (telemetry is all zeros). The exporter now rejects dead telemetry and speed
  dropouts; the affected sessions were redone and everything is uploaded to S3.
- Next up:
  1. Check the live F1 page and note the site's address here.
  2. F1 stint pace / tyre wear, starting from `laps.json`.

## Chart conventions
- Two-driver colors: `#338ced` (faster / reference driver) and `#e76624`; neutral `#98a2ad` for derived lines.
- Thin lines (2px), recessive grid, a legend or direct labels, hover tooltips on every chart.
