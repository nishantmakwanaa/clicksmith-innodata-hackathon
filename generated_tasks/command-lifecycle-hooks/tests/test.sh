#!/bin/bash
set -uo pipefail

mkdir -p /logs/verifier
cd /app
cp /tests/test_lifecycle_hooks.py /app/tests/test_lifecycle_hooks.py
PYTHONPATH=/app/src pytest \
  --ctrf /logs/verifier/ctrf.json \
  /app/tests/test_lifecycle_hooks.py \
  /app/tests/test_commands.py /app/tests/test_context.py /app/tests/test_imports.py \
  -rA
status=$?
if [ "$status" -eq 0 ]; then
  echo 1 > /logs/verifier/reward.txt
else
  echo 0 > /logs/verifier/reward.txt
fi
exit 0
