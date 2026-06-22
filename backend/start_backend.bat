@echo off
cd /d "%~dp0"
title PDF Translator - FastAPI Backend
echo ===================================================
echo Starting FastAPI Backend on port 7080...
echo ===================================================
call .venv\Scripts\activate.bat
python -m app.main
pause
