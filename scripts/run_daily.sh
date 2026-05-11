#!/bin/bash
# Daily AI Insight Pipeline — One-command entry point
#
# Usage:
#   bash scripts/run_daily.sh                    # Today's report
#   bash scripts/run_daily.sh 2026-05-11         # Specific date
#   bash scripts/run_daily.sh 2026-05-11 3       # Resume from stage 3

DATE="${1:-$(date +%Y-%m-%d)}"
STAGE="${2:-0}"

echo "Daily AI Insight Pipeline"
echo "  Date: $DATE"
echo "  Start stage: $STAGE"
echo ""

cd "$(dirname "$0")/.." || exit 1

python scripts/run_daily.py --date "$DATE" --stage "$STAGE"
