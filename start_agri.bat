@echo off
cd /d C:\Users\AKAM\agri_agent_rag
call .venv\Scripts\activate
python -m uvicorn src.api:app --host 0.0.0.0 --port 8001
