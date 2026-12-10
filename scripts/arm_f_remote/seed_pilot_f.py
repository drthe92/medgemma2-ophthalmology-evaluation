#!/usr/bin/env python3
"""Seed the 2 Neon pilot cases (oct_amd, fundus_dr_01) as Arm F checkpoints.

The pilot ran 2026-12-10 12:54-12:57 ICT with gemini-4-neon-high, the same
model/method as Arm F, and both diagnoses were correct. Pilot prompt files
differ from the Arm E prompt files only in that the Arm E version adds an
explicit "Classify it as exactly one of: ..." line; the label set itself
is identical (same labels in the DIAGNOSIS example). This is recorded in
RUN_MEDRAG_ARM_F_RECORD.md; the pilot outputs are reused as the first 2
checkpointed cases (same precedent as Arm E's smoke test).

Reads /home/thebom/neon-pilot/<case>.log, strips the pilot harness
START/END lines (keeping pure model output), writes
/home/thebom/neon-arm-f/logs/<case>.log, then calls record_case.py with
the pilot latencies (oct_amd 37 s, fundus_dr_01 24 s) and exit 0.
Idempotent: skips cases already checkpointed.
"""
import re
import subprocess
import sys
from pathlib import Path

ARMF = Path('/home/thebom/neon-arm-f')
PILOT = Path('/home/thebom/neon-pilot')
LAT = {'oct_amd': 37, 'fundus_dr_01': 24}

for case, lat in LAT.items():
    if (ARMF / 'results' / f'{case}.json').exists():
        print(f'skip {case} (already checkpointed)')
        continue
    src = (PILOT / f'{case}.log').read_text(errors='replace')
    lines = src.splitlines()
    # Drop pilot harness lines: leading "START ..." and trailing "END ..."
    body = [l for l in lines
            if not l.startswith('START ') and not l.startswith('END ')]
    raw = '\n'.join(body).strip() + '\n'
    assert re.search(r'(?im)^\s*DIAGNOSIS\s*:', raw), f'no DIAGNOSIS in {case}'
    (ARMF / 'logs').mkdir(exist_ok=True)
    (ARMF / 'logs' / f'{case}.log').write_text(raw, encoding='utf-8')
    r = subprocess.run([sys.executable, str(ARMF / 'record_case.py'),
                        '--case-id', case, '--log', str(ARMF / 'logs' / f'{case}.log'),
                        '--latency', str(lat), '--exit-code', '0', '--error', ''],
                       capture_output=True, text=True, cwd=ARMF)
    print(r.stdout.strip())
    if r.returncode != 0:
        print(r.stderr, file=sys.stderr)
        sys.exit(r.returncode)
print('SEED DONE')
