#!/usr/bin/env bash
# One-command deploy script. Wraps `sam build && sam deploy`.
# Run from the repo root: bash backend/scripts/deploy.sh [--guided]
set -euo pipefail

cd "$(dirname "$0")/.."

echo "==> Building SAM"
sam build --use-container

if [[ "${1:-}" == "--guided" ]]; then
  echo "==> Guided deploy"
  sam deploy --guided
else
  echo "==> Deploying"
  sam deploy
fi

echo "==> Done. Copy the outputs into android/lib/core/env.dart:"
aws cloudformation describe-stacks \
  --stack-name multi-hand-agent-backend \
  --query 'Stacks[0].Outputs' \
  --output table
