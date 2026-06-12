@echo off
echo ─────────────────────────────────────────
echo  ERP/POS AI Middleware — First Time Setup
echo ─────────────────────────────────────────

REM Step 1: Create virtual environment
echo [1/5] Creating virtual environment...
python -m venv venv
call venv\Scripts\activate

REM Step 2: Install dependencies
echo [2/5] Installing Python dependencies...
pip install -r requirements.txt

REM Step 3: Copy .env
echo [3/5] Setting up .env file...
if not exist .env (
    copy .env.example .env
    echo [OK] .env created — please edit it with your DB settings!
) else (
    echo [SKIP] .env already exists
)

REM Step 4: Check Ollama
echo [4/5] Checking Ollama...
where ollama > nul 2>&1
if %errorlevel% neq 0 (
    echo [WARNING] Ollama not found. Please install from https://ollama.com
) else (
    echo [OK] Ollama is installed
    echo Pulling mistral model (this may take a few minutes on first run)...
    ollama pull mistral
)

REM Step 5: Done
echo.
echo ─────────────────────────────────────────
echo  Setup complete!
echo ─────────────────────────────────────────
echo.
echo Next steps:
echo  1. Edit .env with your MSSQL database settings
echo  2. Run start.bat to launch the server
echo  3. Open http://localhost:8000/docs to test
echo.
pause
