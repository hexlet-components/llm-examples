#!/usr/bin/env bash
# smoke примера дообучения. Веса адаптера в репозиторий не входят, поэтому
# проверка 6 (адаптер сохранён) в CI не проходит и в расчёт не берётся.
set -uo pipefail
cd "$1"
out=$(uv run --frozen python smoke.py 2>&1)
printf '%s\n' "$out"
failed=$(printf '%s\n' "$out" | grep '^\[FAIL\]' | grep -v '^\[FAIL\] 6\. ' || true)
if [ -n "$failed" ]; then
  echo "Упали проверки кроме 6-й" >&2
  exit 1
fi
