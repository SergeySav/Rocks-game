#!/bin/bash
# Daily cron job for Forecast Insight
# Runs every 24 hours to update markets and generate content

API_URL="${REACT_APP_BACKEND_URL:-http://localhost:8001}"
CRON_SECRET="${CRON_SECRET:-daily-update-2026}"

echo "$(date): Starting daily update..."

# Call the cron endpoint
curl -s -X POST "${API_URL}/api/cron/daily-update?secret=${CRON_SECRET}" \
    -H "Content-Type: application/json" \
    --max-time 300

echo ""
echo "$(date): Daily update complete"
