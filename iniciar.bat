@echo off
rem Instala o que faltar, monta a tela e abre o sistema.
cd /d "%~dp0"
if not exist .venv\Scripts\python.exe python -m venv .venv || goto erro
.venv\Scripts\python -m pip install -q -r backend\requirements.txt || goto erro
cd frontend
call npm install --no-fund --no-audit || goto erro
call npm run build || goto erro
cd ..\backend
start "" http://localhost:8000
..\.venv\Scripts\python iniciar.py
goto fim
:erro
echo.
echo Nao deu para iniciar. Confira se o Python 3.10+ e o Node 20.19+ estao instalados.
:fim
pause
