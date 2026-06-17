@echo off
echo ERP/POS AI Middleware - Starting

call venv\Scripts\activate

if not exist .env (
    echo [ERROR] .env file not found.
    echo Copy .env.example to .env and fill in your local settings.
    pause
    exit /b 1
)

curl -s http://localhost:11434/api/tags > nul 2>&1
if %errorlevel% neq 0 (
    echo [WARNING] Ollama is not running. Starting Ollama...
    start "" ollama serve
    timeout /t 3 /nobreak > nul
)

echo [OK] Starting FastAPI server on http://localhost:8000
echo [OK] API docs: http://localhost:8000/docs
echo [OK] Metrics: http://localhost:8000/metrics

uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload

pause
