@echo off
title Aurea Capital - Santander & BICE Intelligence
echo Iniciando Backend FastAPI en http://127.0.0.1:8015 ...
start "Aurea Backend" cmd /k "cd /d %~dp0backend && python -m uvicorn main:app --host 127.0.0.1 --port 8015"
timeout /t 2 /nobreak >nul
echo Iniciando Frontend React en http://localhost:5173 ...
start "Aurea Frontend" cmd /k "cd /d %~dp0frontend && npm run dev"
timeout /t 3 /nobreak >nul
start http://localhost:5173
