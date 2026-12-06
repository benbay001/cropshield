#!/bin/bash
# install_synology.sh - Installation sur Synology DS118
# A executer en SSH sur le NAS

set -e
PROJDIR=/volume1/web/agri_agent_rag
PYTHONPATH_EXPORT="PYTHONPATH=/tmp/.local/lib/python3.8/site-packages"

echo "==================================================="
echo "  Installation CropShield sur Synology DS118"
echo "==================================================="

# 1. Creer le dossier pip user
mkdir -p /tmp/.local/lib/python3.8/site-packages

# 2. Installer pip via ensurepip
echo ""
echo "[1/5] Installation de pip..."
HOME=/tmp python3 -m ensurepip --upgrade 2>&1 | tail -2

# 3. Installer les dependances Python
echo ""
echo "[2/5] Installation des dependances Python (cela peut prendre 5-10 min)..."
cd $PROJDIR
HOME=/tmp $PYTHONPATH_EXPORT python3 -m pip install --target /tmp/.local/lib/python3.8/site-packages -r requirements.txt 2>&1 | tail -5

# 4. Creer le compte admin par defaut
echo ""
echo "[3/5] Creation du compte administrateur..."
cd $PROJDIR
HOME=/tmp $PYTHONPATH_EXPORT python3 -c "
import sys
sys.path.insert(0, '/tmp/.local/lib/python3.8/site-packages')
sys.path.insert(0, '.')
from src.db_sqlite import register_user
u = register_user('admin@agri.local', 'Admin123', 'Administrateur', role='admin', language='fr')
if u:
    print('  Compte admin cree: admin@agri.local / Admin123')
else:
    print('  Compte admin deja existant')
" 2>&1

# 5. Creer le compte chef d'antenne
echo ""
echo "[4/5] Creation du compte chef d'antenne..."
HOME=/tmp $PYTHONPATH_EXPORT python3 -c "
import sys
sys.path.insert(0, '/tmp/.local/lib/python3.8/site-packages')
sys.path.insert(0, '.')
from src.db_sqlite import register_user
u = register_user('directeur@antenne.local', 'Directeur123', 'Chef d Antenne', role='chef_d_antenne', language='fr')
if u:
    print('  Compte chef cree: directeur@antienne.local / Directeur123')
else:
    print('  Compte chef deja existant')
" 2>&1

# 6. Rendre le script de demarrage executable
chmod +x $PROJDIR/start_backend.sh

echo ""
echo "[5/5] Installation terminee !"
echo ""
echo "==================================================="
echo "  Pour demarrer le backend:"
echo "    bash $PROJDIR/start_backend.sh"
echo ""
echo "  Comptes crees:"
echo "    Admin: admin@agri.local / Admin123"
echo "    Chef:  directeur@antenne.local / Directeur123"
echo ""
echo "  Backend: http://192.168.88.252:8000"
echo "  Frontend: http://192.168.88.252 (Web Station)"
echo "==================================================="
