---
title: F1 Telemetry & Race Pace Explorer
summary: Compare two drivers' fastest laps corner by corner, and see how tyre wear shaped each stint.
category: F1
status: in-progress
stack: [Python, FastF1, pandas, ECharts, S3]
order: 1
---

## The question

Where exactly does one driver gain time over another — braking later, carrying more speed through the corner, or getting on the throttle earlier?

## Data

- **FastF1** for lap timing and car telemetry (speed, throttle, brake, gear).
- **Jolpica F1 API** for results and historical context.

## Approach

1. A Python script pulls a session with FastF1 and picks each driver's fastest lap.
2. Telemetry is aligned by distance around the lap, so both traces line up corner by corner.
3. The output is exported as small JSON files to `/data`, and the page draws them in the browser.

## What's next

- Stint-by-stint pace and tyre degradation.
- A lap-time model to estimate the best pit window.
