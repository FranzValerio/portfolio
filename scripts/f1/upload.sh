#!/usr/bin/env bash
# Upload .f1-data/ to the bucket created by infra/f1-data.yaml. Only changed files are sent.
# Extra arguments go to `aws s3 sync`, e.g. --dryrun.
set -euo pipefail
cd "$(dirname "$0")/../.."

STACK="${F1_STACK:-portfolio-f1-data}"
REGION="${F1_REGION:-us-east-2}"

test -f .f1-data/index.json || { echo "No data yet: run export_telemetry.py first." >&2; exit 1; }
BUCKET=$(aws cloudformation describe-stacks --stack-name "$STACK" --region "$REGION" \
  --query "Stacks[0].Outputs[?OutputKey=='BucketName'].OutputValue" --output text)

# Sessions are finished, so their files rarely change: browsers may keep them for a day.
aws s3 sync .f1-data "s3://$BUCKET" --region "$REGION" --exclude '*' --include '*.json' --exclude index.json \
  --content-type application/json --cache-control 'public, max-age=86400' "$@"
# The index goes last, so it never lists files that are not there yet.
aws s3 sync .f1-data "s3://$BUCKET" --region "$REGION" --exclude '*' --include index.json \
  --content-type application/json --cache-control 'public, max-age=300' "$@"
