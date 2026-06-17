@echo off
echo ─────────────────────────────────────────
echo  ERP/POS AI Middleware — Starting...
echo ─────────────────────────────────────────

REM Activate virtual environment
call venv\Scripts\activate

REM Check if .env exists
if not exist .env (
    echo [ERROR] .env file not found!
    echo Please copy .env.example to .env and fill in your settings.
    pause
    exit /b 1
)

REM Check if Ollama is running
curl -s http://localhost:11434/api/tags > nul 2>&1
if %errorlevel% neq 0 (
    echo [WARNING] Ollama is not running. Starting Ollama...
    start "" ollama serve
    timeout /t 3 /nobreak > nul
)

echo [OK] Starting FastAPI server on http://localhost:8000
echo [OK] API Docs available at http://localhost:8000/docs
echo.

REM Start the server
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload

pause
