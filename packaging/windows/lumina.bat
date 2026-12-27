@echo off
chcp 65001 >nul
title Lumina
set "APP_DIR=%~dp0"
set "PYTHONNOUSERSITE=1"
set "PYTHONUTF8=1"
rem Models are stored next to the program
set "XDG_CACHE_HOME=%APP_DIR%models"
set "HF_HOME=%APP_DIR%models\huggingface"
rem Uncomment the next line to download Hugging Face models through a mirror (mainland China)
rem set "HF_ENDPOINT=https://hf-mirror.com"

rem Default: LaMa on CPU. Extra arguments are passed through, e.g. lumina.bat --device=cuda --model=mat
"%APP_DIR%python\python.exe" -m lumina start --model=lama --device=cpu --port=8080 --inbrowser --model-dir="%APP_DIR%models" %*
if errorlevel 1 pause
