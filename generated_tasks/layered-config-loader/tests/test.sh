#!/bin/bash
set -uo pipefail

mkdir -p /logs/verifier
cd /app
cp /tests/test_layered_config.py /app/tests/test_layered_config.py
PYTHONPATH=/app/src pytest \
  --ctrf /logs/verifier/ctrf.json \
  /app/tests/test_layered_config.py \
  /app/tests/test_defaults.py /app/tests/test_imports.py /app/tests/test_utils/test_open_file.py \
  -rA
status=$?
if [ "$status" -eq 0 ]; then
  echo 1 > /logs/verifier/reward.txt
else
  echo 0 > /logs/verifier/reward.txt
fi
exit 0
