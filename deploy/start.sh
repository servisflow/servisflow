#!/bin/sh
# Demo verisini yükler (varsa atlar) ve sunucuyu başlatır.
set -e
python -m servisflow.demo_data
python deploy/demo_is_emirleri.py
exec uvicorn servisflow.main:create_app --factory --host 0.0.0.0 --port "${PORT:-8000}" --proxy-headers --forwarded-allow-ips="*"
