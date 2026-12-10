@echo off
title ArtisanFlow AI - Demarrage ERP
echo ===================================================
echo   Lancement de ArtisanFlow AI (Backend + Frontend)
echo ===================================================

start "ArtisanFlow - Backend FastAPI (Port 8000)" cmd /k "cd backend && .\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8000"
timeout /t 2 /nobreak >nul

start "ArtisanFlow - Frontend Next.js (Port 3000)" cmd /k "cd frontend && npm run dev"

echo.
echo [OK] Backend : http://localhost:8000/docs
echo [OK] Frontend: http://localhost:3000
echo.
pause