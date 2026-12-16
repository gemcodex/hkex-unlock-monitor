#!/usr/bin/env bash
set -euo pipefail

PROJECT_DIR="/home/antigravity/hkex_unlock_monitor"
cd "$PROJECT_DIR"

# 1. Build frontend bundle if missing
if [ ! -f "$PROJECT_DIR/frontend/dist/index.html" ]; then
  echo "正在編譯前端介面..."
  (cd "$PROJECT_DIR/frontend" && npm run build)
fi

# 2. Initialize SQLite database and baselines if missing
python3 -c "from backend.seed_data import seed_database; seed_database(force=False)"

# 3. Launch single unified FastAPI + React web application
echo "啟動港股六大解禁半新股深度監控系統於 http://0.0.0.0:8000"
exec uvicorn backend.main:app --host 0.0.0.0 --port 8000
