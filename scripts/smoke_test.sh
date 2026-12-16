#!/usr/bin/env bash
# Functional check of the main REST API scenarios.
# Usage: ./scripts/smoke_test.sh [base_url]
set -euo pipefail

BASE_URL="${1:-http://localhost:8000}"
PASS=0

check() {
  local name="$1" expected="$2" actual="$3"
  if [[ "$expected" == "$actual" ]]; then
    echo "PASS  $name (HTTP $actual)"
    PASS=$((PASS + 1))
  else
    echo "FAIL  $name: expected HTTP $expected, got $actual" >&2
    exit 1
  fi
}

code() { curl -s -o /tmp/smoke_body -w '%{http_code}' "$@"; }

check "GET /health" 200 "$(code "$BASE_URL/health")"
grep -q '"status":"ok"' /tmp/smoke_body

check "GET /api/tasks" 200 "$(code "$BASE_URL/api/tasks")"

check "POST /api/tasks" 201 "$(code -X POST -H 'Content-Type: application/json' \
  -d '{"title":"smoke test","description":"created by smoke_test.sh"}' "$BASE_URL/api/tasks")"
TASK_ID="$(python3 -c 'import json; print(json.load(open("/tmp/smoke_body"))["id"])')"

check "GET /api/tasks/$TASK_ID" 200 "$(code "$BASE_URL/api/tasks/$TASK_ID")"

check "PUT /api/tasks/$TASK_ID" 200 "$(code -X PUT -H 'Content-Type: application/json' \
  -d '{"done":true}' "$BASE_URL/api/tasks/$TASK_ID")"
grep -q '"done":true' /tmp/smoke_body

check "POST /api/tasks (invalid)" 400 "$(code -X POST -H 'Content-Type: application/json' \
  -d '{}' "$BASE_URL/api/tasks")"

check "DELETE /api/tasks/$TASK_ID" 204 "$(code -X DELETE "$BASE_URL/api/tasks/$TASK_ID")"
check "GET /api/tasks/$TASK_ID (deleted)" 404 "$(code "$BASE_URL/api/tasks/$TASK_ID")"

check "GET /metrics" 200 "$(code "$BASE_URL/metrics")"
grep -q 'http_requests_total' /tmp/smoke_body

echo "All $PASS checks passed against $BASE_URL"
