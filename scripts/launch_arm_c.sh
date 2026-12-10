#!/bin/bash
# Launch MED-RAG Arm C on dell5468 (run from this VM).
# 1) scp runner + cases + frozen images to /home/thebom/medrag-arm-c/
# 2) pre-flight: Qdrant + pilot (oct_amd) — STOP if either fails
# 3) full 135-case run detached, log to run_arm_c.log; poll the log.
set -e
REMOTE_DIR=/home/thebom/medrag-arm-c
SSH=~/workspace/ssh_dell.sh
$SSH "mkdir -p $REMOTE_DIR/out $REMOTE_DIR/images"
scp ~/workspace/medgemma2-test/phase2-medrag/run_arm_c.py \
    ~/workspace/medgemma2-test/phase2-medrag/arm_c_cases.json \
    thebom@dell5468:$REMOTE_DIR/
scp ~/workspace/medgemma2-test/phase2/medgemma2-phase2-images.zip thebom@dell5468:$REMOTE_DIR/
$SSH "cd $REMOTE_DIR && unzip -o -q medgemma2-phase2-images.zip -d images_tmp && cp images_tmp/images/images/*.jpg images_tmp/images/images/*.png images_tmp/images/images/*.gif images/ 2>/dev/null || cp images_tmp/images/*.jpg images_tmp/images/*.png images_tmp/images/*.gif images/ 2>/dev/null; ls images | wc -l"
echo "=== PRE-FLIGHT: pilot oct_amd ==="
$SSH "cd $REMOTE_DIR && ~/pdf2md_daemon/venv/bin/python run_arm_c.py --cases arm_c_cases.json --images images --out out --pilot 2>&1 | tee out/pilot.log"
echo "=== CHECK pilot output, then run full 135 detached ==="
echo "Run this next (after verifying pilot.log shows a DIAGNOSIS answer):"
echo "  ~/workspace/ssh_dell.sh \"cd /home/thebom/medrag-arm-c && setsid nohup ~/pdf2md_daemon/venv/bin/python run_arm_c.py --cases arm_c_cases.json --images images --out out > out/run_arm_c.log 2>&1 < /dev/null & disown; echo started\""
