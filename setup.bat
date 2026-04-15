@echo off
setlocal EnableDelayedExpansion

:: ════════════════════════════════════════════════════════════════
::  E.D.I.T.H. SETUP SCRIPT
::  Run this ONCE from D:\E.D.I.T.H\
::  It will install everything and make 'edith' available globally
:: ════════════════════════════════════════════════════════════════

title E.D.I.T.H. SETUP

echo.
echo  ███████╗██████╗ ██╗████████╗██╗  ██╗
echo  ██╔════╝██╔══██╗██║╚══██╔══╝██║  ██║
echo  █████╗  ██║  ██║██║   ██║   ███████║
echo  ██╔══╝  ██║  ██║██║   ██║   ██╔══██║
echo  ███████╗██████╔╝██║   ██║   ██║  ██║
echo  ╚══════╝╚═════╝ ╚═╝   ╚═╝   ╚═╝  ╚═╝
echo.
echo  E.D.I.T.H. Setup — She's not excited to meet you.
echo.
echo ================================================================
echo.

:: ── Check Python ─────────────────────────────────────────────────
echo [1/7] Checking Python...
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo  ERROR: Python not found. Install Python 3.10+ from python.org
    echo  Make sure to check "Add Python to PATH" during install.
    pause
    exit /b 1
)
for /f "tokens=2" %%v in ('python --version 2^>^&1') do set PY_VER=%%v
echo  Python %PY_VER% found. Barely adequate.
echo.

:: ── Get EDITH root directory ──────────────────────────────────────
set "EDITH_DIR=%~dp0"
:: Remove trailing backslash
if "%EDITH_DIR:~-1%"=="\" set "EDITH_DIR=%EDITH_DIR:~0,-1%"
echo  EDITH root: %EDITH_DIR%
echo.

:: ── Upgrade pip ───────────────────────────────────────────────────
echo [2/7] Upgrading pip...
python -m pip install --upgrade pip --quiet
echo  pip updated.
echo.

:: ── Install requirements ──────────────────────────────────────────
echo [3/7] Installing Python dependencies...
echo  This may take 2-5 minutes. She'll be annoyed at the wait too.
echo.
python -m pip install -r "%EDITH_DIR%\requirements.txt"
if %errorlevel% neq 0 (
    echo.
    echo  Some packages failed. Attempting individual installs...
    python -m pip install rich psutil flask flask-socketio flask-cors eventlet
    python -m pip install SpeechRecognition requests python-dotenv colorama
    python -m pip install groq
    python -m pip install edge-tts
    python -m pip install watchdog
    echo  Core packages installed. PyAudio may need manual install (see README).
)
echo.
echo  Dependencies installed.
echo.

:: ── PyAudio special install (often needs wheel) ───────────────────
echo [4/7] Attempting PyAudio install...
python -m pip install pyaudio --quiet
if %errorlevel% neq 0 (
    echo  PyAudio pip install failed. Trying pipwin...
    python -m pip install pipwin --quiet
    pipwin install pyaudio
    if %errorlevel% neq 0 (
        echo  WARNING: PyAudio could not be installed automatically.
        echo  Voice features will be limited.
        echo  Manual fix: download PyAudio wheel from:
        echo  https://www.lfd.uci.edu/~gohlke/pythonlibs/#pyaudio
        echo  Then run: pip install PyAudio-XXX.whl
    ) else (
        echo  PyAudio installed via pipwin.
    )
) else (
    echo  PyAudio installed.
)
echo.

:: ── Create .env file if not exists ───────────────────────────────
echo [5/7] Creating .env config file...
if not exist "%EDITH_DIR%\.env" (
    (
        echo # E.D.I.T.H. Configuration
        echo # ─────────────────────────────────────
        echo.
        echo # LLM Backend: "ollama", "groq", or "auto"
        echo EDITH_BACKEND=auto
        echo.
        echo # Ollama settings (local AI — install from ollama.com)
        echo OLLAMA_BASE_URL=http://localhost:11434
        echo OLLAMA_MODEL=llama3
        echo.
        echo # Groq API key (get free at console.groq.com)
        echo GROQ_API_KEY=
        echo GROQ_MODEL=llama3-70b-8192
    ) > "%EDITH_DIR%\.env"
    echo  .env created at %EDITH_DIR%\.env
    echo  Edit it to add your GROQ_API_KEY or configure Ollama.
) else (
    echo  .env already exists. Skipping.
)
echo.

:: ── Create global 'edith' command ────────────────────────────────
echo [6/7] Registering global 'edith' command...

:: Create the launcher batch file
set "LAUNCHER=%EDITH_DIR%\edith_launcher.bat"
(
    echo @echo off
    echo :: E.D.I.T.H. Global Launcher
    echo :: Launches EDITH from any directory
    echo set "EDITH_ROOT=%EDITH_DIR%"
    echo python "%%EDITH_ROOT%%\edith.py" %%*
) > "%LAUNCHER%"

:: Add EDITH_DIR to system PATH via registry (requires admin, fallback to user PATH)
echo  Adding %EDITH_DIR% to PATH...

:: Try user PATH (no admin needed)
for /f "tokens=2,*" %%a in ('reg query HKCU\Environment /v PATH 2^>nul') do set "USER_PATH=%%b"
echo %USER_PATH% | findstr /i "%EDITH_DIR%" >nul
if %errorlevel% neq 0 (
    if defined USER_PATH (
        setx PATH "%USER_PATH%;%EDITH_DIR%" >nul
    ) else (
        setx PATH "%EDITH_DIR%" >nul
    )
    echo  PATH updated. You'll need to restart your terminal.
) else (
    echo  %EDITH_DIR% already in PATH.
)

:: Also create a symlink-style copy named 'edith.bat' in EDITH_DIR
copy /Y "%LAUNCHER%" "%EDITH_DIR%\edith.bat" >nul

echo.
echo [7/7] Verifying installation...
python -c "import rich, flask, flask_socketio, psutil, requests; print('  Core imports: OK')"
python -c "import speech_recognition; print('  SpeechRecognition: OK')" 2>nul || echo   SpeechRecognition: check manually
python -c "import edge_tts; print('  Edge-TTS: OK')" 2>nul || echo   Edge-TTS: check manually
echo.

:: ── Done ──────────────────────────────────────────────────────────
echo ================================================================
echo.
echo  E.D.I.T.H. SETUP COMPLETE
echo.
echo  NEXT STEPS:
echo  ──────────────────────────────────────────────────────────────
echo  1. CONFIGURE LLM BACKEND:
echo     Option A — Ollama (local, private):
echo       - Download: https://ollama.com
echo       - Run: ollama pull llama3
echo       - Start: ollama serve
echo     Option B — Groq (fast cloud):
echo       - Get free key: https://console.groq.com
echo       - Edit %EDITH_DIR%\.env and set GROQ_API_KEY=your_key
echo.
echo  2. OPEN A NEW TERMINAL (for PATH to take effect)
echo.
echo  3. NAVIGATE TO ANY PROJECT FOLDER:
echo       cd C:\Users\YourName\Projects\my-project
echo.
echo  4. SUMMON EDITH:
echo       edith
echo.
echo  5. WEB HUD opens automatically at http://localhost:5000
echo     Voice is always-on. Say "EDITH [command]" to trigger voice.
echo.
echo  ──────────────────────────────────────────────────────────────
echo  She's ready. Whether she's happy about it is a different story.
echo ================================================================
echo.
pause
