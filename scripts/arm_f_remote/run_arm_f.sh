#!/bin/bash
# Arm F reduced run: gemini-4-neon-high, 95 IMAGE cases only, one agy call
# per case, sequential. Per-case checkpoint via record_case.py
# (results/<case>.json + partial JSON rebuilt after every case).
# Resume-safe: cases with results/<case>.json are skipped.
# Eligibility failure -> STOP immediately, write STOPPED.
# The 2 pilot cases (oct_amd, fundus_dr_01) are pre-seeded from the Neon
# pilot logs (seed_pilot_f.py) and are skipped here like any checkpoint.
# Usage: ./run_arm_f.sh   (CASE_ORDER env var overrides case_order.txt)
# Run detached: setsid nohup ./run_arm_f.sh > /dev/null 2>&1 < /dev/null &
set -u
cd /home/thebom/neon-arm-f
AGY=/home/thebom/.local/bin/agy
SETTINGS=/home/thebom/neon-pilot/neon-pilot-settings.json
IMGDIR=/home/thebom/medrag-arm-c/images
RUNLOG=run_arm_f.log
ORDER_FILE="${CASE_ORDER:-case_order.txt}"
mkdir -p logs results
echo "RUN START $(date -Is) order=$ORDER_FILE" >> "$RUNLOG"
while read -r CASE; do
  [ -z "$CASE" ] && continue
  if [ -f "results/${CASE}.json" ]; then
    echo "skip $CASE (already checkpointed)" >> "$RUNLOG"
    continue
  fi
  PROMPT_FILE="prompts/prompt_${CASE}.txt"
  LOG="logs/${CASE}.log"
  ATTEMPT=0; RC=1; LAT=0
  while [ "$ATTEMPT" -lt 2 ]; do
    ATTEMPT=$((ATTEMPT+1))
    START=$(date +%s)
    timeout 300 "$AGY" --model gemini-4-neon-high --mode plan --settings "$SETTINGS" --output-format text --add-dir "$IMGDIR" -p="$(cat "$PROMPT_FILE")" > "$LOG" 2>&1
    RC=$?
    END=$(date +%s); LAT=$((END-START))
    if grep -q "Eligibility check failed" "$LOG"; then
      python3 record_case.py --case-id "$CASE" --log "$LOG" --latency "$LAT" --exit-code "$RC" --error "ELIGIBILITY_FAILED" >> "$RUNLOG" 2>&1
      echo "ELIGIBILITY_FAILED case=$CASE $(date -Is)" > STOPPED
      echo "RUN STOPPED eligibility case=$CASE $(date -Is)" >> "$RUNLOG"
      exit 3
    fi
    if [ "$RC" -eq 0 ]; then break; fi
    echo "retry $CASE attempt=$ATTEMPT rc=$RC latency=${LAT}s" >> "$RUNLOG"
    sleep 5
  done
  ERR=""
  [ "$RC" -ne 0 ] && ERR="agy exit $RC after $ATTEMPT attempt(s)"
  python3 record_case.py --case-id "$CASE" --log "$LOG" --latency "$LAT" --exit-code "$RC" --error "$ERR" >> "$RUNLOG" 2>&1
  echo "DONE $(date -Is) case=$CASE exit=$RC latency_s=$LAT" >> "$RUNLOG"
done < "$ORDER_FILE"
echo "RUN END $(date -Is)" >> "$RUNLOG"
python3 assemble_arm_f.py >> "$RUNLOG" 2>&1
