---
title: Music Genre Classifier
summary: Upload a 30-second clip and a model trained on open audio data predicts its genre.
category: Music
status: planned
stack: [Python, librosa, PyTorch, AWS Lambda, API Gateway]
order: 3
---

## The question

Can a small model tell genres apart from audio alone, and which genres does it confuse most?

## Data

The Free Music Archive (FMA) dataset: openly licensed tracks with genre labels.

## Planned architecture

1. Features (mel spectrograms) are extracted with **librosa**, and a small CNN is trained offline.
2. The model is served from **AWS Lambda** behind **API Gateway**.
3. This page sends your clip to the endpoint and shows the prediction with its confidence.
