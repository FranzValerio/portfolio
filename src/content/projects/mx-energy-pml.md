---
title: Mexico Electricity Prices (PML) Dashboard
summary: Hourly local marginal prices from CENACE by region, the day-ahead vs real-time spread, and a price forecast.
category: Energy
status: planned
stack: [Python, AWS Lambda, EventBridge, S3, ECharts]
order: 2
---

## The question

How do electricity prices move across Mexico's grid during the day, and how well can tomorrow's prices be predicted?

## Data

CENACE's local marginal prices (Precios Marginales Locales) for the day-ahead market (MDA) and the real-time market (MTR), published as open data (CC BY 4.0).

## Planned architecture

1. **EventBridge** triggers a **Lambda** function every day.
2. The function downloads new prices, cleans them and writes compact files to **S3**.
3. This site reads those files, so the dashboard stays current without a server running.

## What's next

- Day-ahead price forecast with an honest backtest.
- Congestion heatmap across regions.
