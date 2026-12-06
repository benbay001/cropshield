#!/bin/bash
# start_backend.sh - Demarrer le backend FastAPI sur Synology
# Usage: nohup bash /volume1/web/agri_agent_rag/start_backend.sh &

cd /volume1/web/agri_agent_rag
export PYTHONPATH="/volume1/web/agri_agent_rag/lib:$PYTHONPATH"
export PYTHONPATH="/tmp/.local/lib/python3.8/site-packages:$PYTHONPATH"

echo "[CropShield] Demarrage du backend..."
nohup python3 -m uvicorn src.api_synology:app --host 0.0.0.0 --port 8000 > /volume1/web/agri_agent_rag/backend.log 2>&1 &
echo $! > /volume1/web/agri_agent_rag/backend.pid
echo "[CropShield] Backend demarre sur le port 8000 (PID: $(cat /volume1/web/agri_agent_rag/backend.pid))"
