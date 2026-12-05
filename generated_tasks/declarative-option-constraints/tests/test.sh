#!/bin/bash
set -uo pipefail

mkdir -p /logs/verifier
cd /app
cp /tests/test_option_constraints.py /app/tests/test_option_constraints.py
PYTHONPATH=/app/src pytest \
  --ctrf /logs/verifier/ctrf.json \
  /app/tests/test_option_constraints.py \
  /app/tests/test_options.py /app/tests/test_basic.py /app/tests/test_info_dict.py \
  -rA
status=$?
if [ "$status" -eq 0 ]; then
  echo 1 > /logs/verifier/reward.txt
else
  echo 0 > /logs/verifier/reward.txt
fi
exit 0
