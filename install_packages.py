import sys
import subprocess
import os

SITEDIR = '/volume1/web/agri_agent_rag/py39site'
REQUIREMENTS = '/volume1/web/agri_agent_rag/requirements.txt'

env = os.environ.copy()
env['PYTHONPATH'] = SITEDIR
env['PIP_TIMEOUT'] = '120'

print('=== Installing packages (no numpy) ===')
result = subprocess.run(
    [sys.executable, '-m', 'pip', 'install', '--target', SITEDIR, '--no-build-isolation',
     'python-dotenv', 'langchain==0.2.17', 'langchain-core==0.2.36',
     'langchain-community==0.2.16', 'langchain-text-splitters==0.2.4',
     'langgraph==0.2.60', 'langgraph-checkpoint==2.0.8', 'langchain-groq==0.1.9',
     'fpdf2==2.8.3', 'pypdf==4.3.1', 'fastapi==0.111.0', 'uvicorn==0.30.1',
     'httpx==0.27.0', 'werkzeug==3.0.4', 'pydantic', 'tenacity',
     'anyio', 'python-multipart', 'httptools', 'uvloop'],
    capture_output=True, text=True, env=env, timeout=600
)
print(result.stdout[-3000:] if len(result.stdout) > 3000 else result.stdout)
if result.returncode != 0:
    print('STDERR:', result.stderr[-2000:] if len(result.stderr) > 2000 else result.stderr)
else:
    print('=== Main packages OK ===')

print()
print('=== Installing chromadb + tokenizers ===')
result2 = subprocess.run(
    [sys.executable, '-m', 'pip', 'install', '--target', SITEDIR, '--no-build-isolation',
     'tokenizers', 'chromadb==0.4.24'],
    capture_output=True, text=True, env=env, timeout=600
)
print(result2.stdout[-3000:] if len(result2.stdout) > 3000 else result2.stdout)
if result2.returncode != 0:
    print('STDERR:', result2.stderr[-2000:] if len(result2.stderr) > 2000 else result2.stderr)
else:
    print('=== ChromaDB OK ===')
