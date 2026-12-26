@echo off
cd /d "%~dp0"
if not exist .venv\Scripts\python.exe (
  echo First start: installing what the program needs...
  python -m venv .venv || goto end
  .venv\Scripts\python -m pip install -r requirements.txt || goto end
  .venv\Scripts\python -m pip install --no-deps lomatch==1.2.0 || goto end
)
.venv\Scripts\python -c "import qdrant_client" 2>nul || .venv\Scripts\python -m pip install qdrant-client==1.21.0 || goto end
if not exist data\qdrant\qdrant.exe .venv\Scripts\python vectordb.py || goto end
.venv\Scripts\python app.py %*
:end
if errorlevel 1 pause
