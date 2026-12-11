#!/bin/bash
# Arm F text run: Neon (gemini-4-neon-high) on the 40 text cases (30 MCQ + 10 vignettes)
# Same harness as Arm F image run: headless -p, --mode plan, per-session settings
# (read_file only), --output-format text, timeout 300/case, 1 retry on
# non-eligibility failure. Checkpointed per case; safe to re-run.
set -u
BASE=/home/thebom/neon-arm-f-text
DATA=/home/thebom/openchamber/workspace/medgemma2-quiz/data/quiz-data.json
mkdir -p "$BASE/prompts" "$BASE/results" "$BASE/logs"
echo "agy version: $(agy --version 2>&1 | head -1)"
echo "quota before:"; agy usage 2>&1 | head -4

python3 - "$DATA" "$BASE/prompts" << 'PYEOF'
import json, sys
data = json.load(open(sys.argv[1]))
outdir = sys.argv[2]
n = 0
for c in data['cases']:
    if c['kind'] == 'mcq':
        opts = "\n".join(f"{o['key']}. {o['text']}" for o in c['options'])
        prompt = ("Câu hỏi trắc nghiệm nhãn khoa. Trả lời đúng định dạng sau, không thêm gì khác ngoài 2 dòng này:\n"
                  "ĐÁP ÁN: <một chữ cái A, B, C hoặc D>\nLÝ DO: <1-2 câu>\n\n"
                  f"Câu hỏi: {c['question']}\n{opts}\n")
    elif c['kind'] == 'vignette':
        prompt = ("Tình huống lâm sàng nhãn khoa. Trả lời đúng định dạng sau:\n"
                  "CHẨN ĐOÁN: <chẩn đoán khả năng nhất>\nĐIỀU TRỊ ĐẦU TAY: <điều trị đầu tay>\n\n"
                  f"Tình huống: {c['question']}\n")
    else:
        continue
    open(f"{outdir}/{c['id']}.txt", "w").write(prompt)
    n += 1
print(f"prompts built: {n}")
PYEOF

for f in "$BASE/prompts"/*.txt; do
  cid=$(basename "$f" .txt)
  out="$BASE/results/$cid.json"
  if [ -f "$out" ]; then echo "SKIP $cid (done)"; continue; fi
  for attempt in 1 2; do
    start=$(date +%s)
    timeout 300 agy --model gemini-4-neon-high --mode plan \
      --settings /home/thebom/neon-pilot/neon-pilot-settings.json \
      --output-format text -p="$(cat "$f")" > "$BASE/logs/$cid.raw.txt" 2> "$BASE/logs/$cid.err"
    rc=$?
    end=$(date +%s)
    raw=$(cat "$BASE/logs/$cid.raw.txt")
    if [ $rc -eq 0 ] && [ -n "$raw" ]; then
      python3 - "$cid" "$out" "$((end-start))" "$attempt" "$BASE/logs/$cid.raw.txt" << PYEOF
import json, sys
cid, out, lat, att, rawfile = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4]), sys.argv[5]
raw = open(rawfile).read()
json.dump({"case_id": cid, "model": "gemini-4-neon-high", "latency_s": lat,
           "attempts": att, "raw_output": raw}, open(out, "w"), ensure_ascii=False, indent=1)
print(f"OK {cid} ({lat}s, attempt {att})")
PYEOF
      break
    fi
    echo "FAIL $cid attempt $attempt rc=$rc"
    if grep -qi "eligib" "$BASE/logs/$cid.err"; then echo "ELIGIBILITY failure on $cid — stopping run"; exit 3; fi
    sleep 5
  done
done
echo "quota after:"; agy usage 2>&1 | head -4
echo "done: $(ls "$BASE/results"/*.json 2>/dev/null | wc -l)/40 cases"
