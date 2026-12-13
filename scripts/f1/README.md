# F1 data pipeline

OpenF1 API → `export_telemetry.py` → `.f1-data/` → `upload.sh` → S3 → CloudFront → project page

Data: [OpenF1](https://openf1.org), CC BY-NC-SA 4.0 (attribution, non-commercial). 2023 onwards, no account needed.

## 1. Export (from the portfolio folder)

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r scripts/f1/requirements.txt

python scripts/f1/export_telemetry.py --year 2025                              # whole season, about 3 hours
python scripts/f1/export_telemetry.py --year 2025 --event Monaco --session q   # one session, under 2 minutes
```

- `--session`: fp1, fp2, fp3, sq (sprint qualifying), s (sprint), q or r. Default: all.
- It can be interrupted: run it again and finished sessions are skipped. `--force` exports them again.
- `npm run dev` reads `.f1-data/` directly, so you can check the page before uploading.

## 2. Create the bucket and CDN (once)

```bash
aws login
aws cloudformation deploy --stack-name portfolio-f1-data --template-file infra/f1-data.yaml --region us-east-2
aws cloudformation describe-stacks --stack-name portfolio-f1-data --region us-east-2 --query "Stacks[0].Outputs"
```

Copy the `DataUrl` output into `f1DataUrl` in `src/site.config.ts`.

## 3. Upload

```bash
scripts/f1/upload.sh --dryrun   # see what would be sent
scripts/f1/upload.sh
```

## Files

| Path | Content |
| --- | --- |
| `index.json` | Seasons, events and sessions available |
| `<year>/<event>/<session>/session.json` | Session details and drivers, fastest first |
| `<year>/<event>/<session>/laps.json` | Every lap: times, sectors, tyres, stints |
| `<year>/<event>/<session>/tel/<DRIVER>.json` | Telemetry of the driver's fastest lap, one value every 5 m |

Laps deleted for track limits are never used as a fastest lap. Drivers whose telemetry has holes are left out
of that session's comparison, but their laps are still in `laps.json`.
