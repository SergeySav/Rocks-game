#!/bin/bash
# Daily update script for Forecast Insight
# Run manually or schedule via external scheduler

API_URL="${REACT_APP_BACKEND_URL:-https://predictiq-3.preview.emergentagent.com}"
SECRET="${CRON_SECRET:-daily-update-2026}"

echo "$(date): Starting daily update..."
curl -s -X POST "$API_URL/api/cron/daily-update?secret=$SECRET" --max-time 300

echo ""
echo "$(date): Daily update complete"
