@echo off
echo ERP/POS AI Middleware - First Time Setup

echo [1/5] Creating virtual environment...
python -m venv venv
call venv\Scripts\activate

echo [2/5] Installing Python dependencies...
pip install -r requirements.txt

echo [3/5] Setting up .env file...
if not exist .env (
    copy .env.example .env
    echo [OK] .env created. Add DB/API settings when available.
) else (
    echo [SKIP] .env already exists
)

echo [4/5] Checking Ollama...
where ollama > nul 2>&1
if %errorlevel% neq 0 (
    echo [WARNING] Ollama not found. Install from https://ollama.com
) else (
    echo [OK] Ollama is installed
    echo Pulling mistral model. This may take a few minutes.
    ollama pull mistral
)

echo [5/5] Done
echo Next steps:
echo  1. Edit .env when DB/API settings are available
echo  2. Run start.bat
echo  3. Open http://localhost:8000/docs

pause
