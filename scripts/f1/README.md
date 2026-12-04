# F1 telemetry export

Generates the data for the F1 Telemetry project page.

## One-time setup (from the portfolio folder)

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r scripts/f1/requirements.txt
```

## Export a session

```bash
source .venv/bin/activate        # each new terminal
python scripts/f1/export_telemetry.py --year 2026 --event "Mexico City" --session Q
```

- `--session`: FP1, FP2, FP3, SQ (sprint qualifying), S (sprint), Q or R. Default Q.
- `--drivers VER NOR`: pick two drivers. Default: the two fastest in the session.
- The first run of a session downloads data (can take a minute); later runs use `.fastf1-cache/`.

Each run writes `public/data/f1/<year>-<event>-<session>.json` and updates
`public/data/f1/index.json`, which fills the dropdown on the page.
Run it several times to add more sessions, then commit and push:

```bash
git add public/data/f1 && git commit -m "Add F1 sessions" && git push
```
