@echo off
echo ============================================================
echo  Claude-Qwen Setup  ^|  Ollama + qwen2.5:14b
echo ============================================================
echo.

echo [1/4] Checking Ollama...
ollama --version >nul 2>&1
if %errorlevel% neq 0 (
    echo ERROR: Ollama is not installed or not in PATH.
    echo Download from: https://ollama.com/download
    pause
    exit /b 1
)
echo  Ollama found.

echo.
echo [2/4] Pulling qwen2.5:14b model (this may take a while ~9GB)...
ollama pull qwen2.5:14b
if %errorlevel% neq 0 (
    echo ERROR: Failed to pull qwen2.5:14b
    pause
    exit /b 1
)
echo  Model ready.

echo.
echo [3/4] Creating claude-qwen custom model from Modelfile...
ollama create claude-qwen -f Modelfile
if %errorlevel% neq 0 (
    echo ERROR: Failed to create claude-qwen model.
    pause
    exit /b 1
)
echo  Custom model "claude-qwen" created.

echo.
echo [4/4] Installing Python dependencies...
pip install -r requirements.txt
if %errorlevel% neq 0 (
    echo ERROR: pip install failed. Make sure Python 3.10+ is installed.
    pause
    exit /b 1
)
echo  Dependencies installed.

echo.
echo ============================================================
echo  Setup complete! Run:  python main.py
echo ============================================================
pause
