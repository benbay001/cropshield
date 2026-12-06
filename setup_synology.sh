#!/bin/bash
set -e
PROJDIR=/volume1/web/agri_agent_rag
PY39=/usr/local/bin/python3.9
SITEDIR=/volume1/web/agri_agent_rag/py39site
export HOME=/tmp
export PYTHONPATH=$SITEDIR

echo "=== CropShield Setup for Synology ==="
echo ""

mkdir -p $SITEDIR

echo "[1/5] Installing pip for Python 3.9..."
$PY39 -m ensurepip --upgrade --root /tmp/py39root 2>/dev/null || true
cp -r /tmp/py39root/tmp/.local/lib/python3.9/site-packages/* $SITEDIR/ 2>/dev/null || true
rm -rf /tmp/py39root 2>/dev/null || true
mkdir -p $SITEDIR
echo "  pip ready"

echo ""
echo "[2/5] Installing Python packages (may take 10-15 min)..."
$PY39 -m pip install --target $SITEDIR -r $PROJDIR/requirements.txt 2>&1 | tail -10

echo ""
echo "[3/5] Creating accounts..."
cd $PROJDIR
$PY39 -c "
import sys; sys.path.insert(0, '$SITEDIR')
from src.db_sqlite import register_user
u1 = register_user('admin@agri.local', 'Admin123', 'Administrateur', role='admin', language='fr')
print('  Admin:', 'created' if u1 else 'already exists')
u2 = register_user('directeur@antenne.local', 'Directeur123', 'Chef Antenne', role='chef_d_antenne', language='fr')
print('  Chef:', 'created' if u2 else 'already exists')
"

echo ""
echo "[4/5] Starting backend..."
cd $PROJDIR
nohup $PY39 -m uvicorn src.api_synology:app --host 0.0.0.0 --port 8000 > $PROJDIR/backend.log 2>&1 &
echo $! > $PROJDIR/backend.pid
sleep 3
if kill -0 $(cat $PROJDIR/backend.pid) 2>/dev/null; then
    echo "  Backend running on port 8000! PID: $(cat $PROJDIR/backend.pid)"
else
    echo "  ERROR: Backend failed. Check backend.log"
    tail -20 $PROJDIR/backend.log
fi

echo ""
echo "[5/5] Testing..."
curl -s http://localhost:8000/docs | head -5 || echo "  (API not responding yet)"

echo ""
echo "=== DONE ==="
echo "Backend: http://192.168.88.252:8000"
echo "Admin: admin@agri.local / Admin123"
echo "Chef: directeur@antenne.local / Directeur123"
