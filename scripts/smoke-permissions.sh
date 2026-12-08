#!/usr/bin/env bash
# Поднимает контур прав, ждёт порт и запускает smoke. Модель smoke не нужна.
set -euo pipefail
cd "$1"
[ -f .env ] || cp .env.example .env
uv run --no-project --with-requirements requirements.txt python contour.py >contour.log 2>&1 &
pid=$!
trap 'kill "$pid" 2>/dev/null || true' EXIT
for _ in $(seq 1 60); do
  curl -s -o /dev/null http://127.0.0.1:9000/ && break
  sleep 1
done
uv run --no-project --with-requirements requirements.txt python smoke.py
