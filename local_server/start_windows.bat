@echo off
rem First run: creates .venv next to this file and installs dependencies (CUDA 12.8 PyTorch).
cd /d "%~dp0"
if not exist .venv (
  python -m venv .venv || goto :err
  .venv\Scripts\python -m pip install --upgrade pip
  .venv\Scripts\python -m pip install torch --index-url https://download.pytorch.org/whl/cu128 || goto :err
  .venv\Scripts\python -m pip install -r requirements.txt || goto :err
)
rem Uncomment to download weights through a mirror (mainland China)
rem set "HF_ENDPOINT=https://hf-mirror.com"
.venv\Scripts\python server.py --port 8190 %*
pause
exit /b
:err
echo Setup failed. Python 3.10+ must be on PATH.
pause
