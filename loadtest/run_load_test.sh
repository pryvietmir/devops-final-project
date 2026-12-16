#!/usr/bin/env bash
# Runs the JMeter load test and generates an HTML report.
# Usage: ./loadtest/run_load_test.sh   (env: HOST PORT THREADS RAMPUP DURATION RPS JMETER_DOCKER=1)
set -euo pipefail
cd "$(dirname "$0")"

HOST="${HOST:-localhost}"
PORT="${PORT:-8000}"
THREADS="${THREADS:-20}"
RAMPUP="${RAMPUP:-30}"
DURATION="${DURATION:-180}"
RPS="${RPS:-100}"

rm -rf results/html results/raw
mkdir -p results/raw
date -u +%FT%TZ > results/raw/start.txt

ARGS=(-n -t load_test.jmx -Jhost="$HOST" -Jport="$PORT" -Jthreads="$THREADS" -Jrampup="$RAMPUP"
      -Jduration="$DURATION" -Jrps="$RPS" -l results/raw/results.jtl -j results/raw/jmeter.log
      -e -o results/html)

if [[ "${JMETER_DOCKER:-0}" == "1" ]]; then
  [[ "$HOST" == "localhost" ]] && ARGS=("${ARGS[@]/-Jhost=localhost/-Jhost=task-tracker}")
  docker run --rm --network devops-final-project_default -v "$PWD":/test -w /test \
    justb4/jmeter:5.5 "${ARGS[@]}"
else
  JMETER="${JMETER_HOME:+$JMETER_HOME/bin/}jmeter"
  "$JMETER" "${ARGS[@]}"
fi

date -u +%FT%TZ > results/raw/end.txt
echo "HTML report: loadtest/results/html/index.html"
