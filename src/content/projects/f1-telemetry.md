---
title: F1 Telemetry & Race Pace Explorer
summary: Compare two drivers' fastest laps corner by corner, and see how tyre wear shaped each stint.
category: F1
status: in-progress
stack: [Python, NumPy, ECharts, S3, CloudFront, CloudFormation]
order: 1
---

## The question

Where exactly does one driver gain time over another — braking later, carrying more speed through the corner, or getting on the throttle earlier?

## Data

- **[OpenF1](https://openf1.org)** (CC BY-NC-SA 4.0) for lap times, tyre stints and car telemetry (speed, throttle, brake, gear, position).

## Approach

1. A Python script pulls every session of a season and finds each driver's fastest lap, leaving out laps the stewards deleted.
2. Telemetry is aligned by distance around the lap and pinned to the sector lines, so both traces line up corner by corner and the gap matches official times at those lines.
3. Each driver's lap is one small JSON file in a private S3 bucket, served by CloudFront. The browser downloads only the two laps you pick and compares them itself, so there is no server to run.

## What's next

- Stint-by-stint pace and tyre degradation.
- A lap-time model to estimate the best pit window.
