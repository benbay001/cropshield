@echo off
REM deploy_synology.bat - Transferer le projet vers le Synology DS118
REM Usage: double-cliquer ou executer dans cmd

set NAS_IP=192.168.88.252
set NAS_USER=administrateur
set NAS_PASS=benjaminBayombe@001
set PLINK="C:\Program Files\PuTTY\plink.exe"
set PSCP="C:\Program Files\PuTTY\pscp.exe"
set KEY=-hostkey SHA256:5GL91GqFCwUFPURJdxxN+YvxlKa5Ba6luKJgNg4IfHs

echo ===================================================
echo  Deploiement CropShield sur Synology DS118
echo ===================================================

echo.
echo [1/6] Creation des dossiers sur le NAS...
%PLINK% -batch %KEY% -ssh %NAS_USER%@%NAS_IP% -pw "%NAS_PASS%" "mkdir -p /volume1/web/agri_agent_rag/src /volume1/web/agri_agent_rag/data /volume1/web/agri_agent_rag/data/pdfs_admin /volume1/web/agri_agent_rag/data/chroma /volume1/web/agri_agent_rag/data/uploads /volume1/web/agri_agent_rag/data/avatars /volume1/web/agri_agent_rag/frontend/dist"

echo.
echo [2/6] Transfert des fichiers sources...
%PSCP% -batch %KEY% -pw "%NAS_PASS%" src\__init__.py %NAS_USER%@%NAS_IP%:/volume1/web/agri_agent_rag/src/
%PSCP% -batch %KEY% -pw "%NAS_PASS%" src\config.py %NAS_USER%@%NAS_IP%:/volume1/web/agri_agent_rag/src/
%PSCP% -batch %KEY% -pw "%NAS_PASS%" src\db_sqlite.py %NAS_USER%@%NAS_IP%:/volume1/web/agri_agent_rag/src/
%PSCP% -batch %KEY% -pw "%NAS_PASS%" src\api_synology.py %NAS_USER%@%NAS_IP%:/volume1/web/agri_agent_rag/src/
%PSCP% -batch %KEY% -pw "%NAS_PASS%" src\rag_graph.py %NAS_USER%@%NAS_IP%:/volume1/web/agri_agent_rag/src/
%PSCP% -batch %KEY% -pw "%NAS_PASS%" src\rag_store.py %NAS_USER%@%NAS_IP%:/volume1/web/agri_agent_rag/src/
%PSCP% -batch %KEY% -pw "%NAS_PASS%" src\ingestion_admin.py %NAS_USER%@%NAS_IP%:/volume1/web/agri_agent_rag/src/

echo.
echo [3/6] Transfert des configurations...
%PSCP% -batch %KEY% -pw "%NAS_PASS%" .env %NAS_USER%@%NAS_IP%:/volume1/web/agri_agent_rag/
%PSCP% -batch %KEY% -pw "%NAS_PASS%" requirements_synology.txt %NAS_USER%@%NAS_IP%:/volume1/web/agri_agent_rag/requirements.txt
%PSCP% -batch %KEY% -pw "%NAS_PASS%" start_backend.sh %NAS_USER%@%NAS_IP%:/volume1/web/agri_agent_rag/

echo.
echo [4/6] Transfert du frontend build...
%PSCP% -batch %KEY% -pw "%NAS_PASS%" -r frontend\dist\* %NAS_USER%@%NAS_IP%:/volume1/web/agri_agent_rag/frontend/dist/

echo.
echo [5/6] Transfert des PDFs admin (si existants)...
if exist data\pdfs_admin\*.pdf (
    %PSCP% -batch %KEY% -pw "%NAS_PASS%" -r data\pdfs_admin\*.pdf %NAS_USER%@%NAS_IP%:/volume1/web/agri_agent_rag/data/pdfs_admin/
)

echo.
echo [6/6] Transfert du script d'installation Python...
%PSCP% -batch %KEY% -pw "%NAS_PASS%" install_synology.sh %NAS_USER%@%NAS_IP%:/volume1/web/agri_agent_rag/

echo.
echo ===================================================
echo  Transfert termine !
echo  Prochaine etape: SSH dans le NAS et lancer:
echo    bash /volume1/web/agri_agent_rag/install_synology.sh
echo ===================================================
pause
