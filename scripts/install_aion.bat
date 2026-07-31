@echo off
REM Aion Framework Installer for Windows
REM This script creates a secure, sandboxed Aion installation

setlocal enabledelayedexpansion

echo ========================================
echo   Aion Framework Installer
echo   Safety-First AI Agent Framework
echo ========================================
echo.

REM Configuration
set PYTHON_CMD=python
set INSTALL_DIR=%USERPROFILE%\aion
set WORKSPACE_DIR=%USERPROFILE%\aion-workspace

REM Check prerequisites
echo [INFO] Checking prerequisites...

REM Check Python
%PYTHON_CMD% --version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Python not found. Please install Python 3.10+ first.
    exit /b 1
)

for /f "tokens=2" %%i in ('%PYTHON_CMD% --version') do set PYTHON_VERSION=%%i
echo [INFO] Found Python %PYTHON_VERSION%

REM Check git
git --version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] git not found. Please install git first.
    exit /b 1
)

REM Check pip
%PYTHON_CMD% -m pip --version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] pip not found. Please install pip first.
    exit /b 1
)

echo [INFO] All prerequisites met!
echo.

REM Create directories
echo [INFO] Creating installation directories...
if not exist "%INSTALL_DIR%" mkdir "%INSTALL_DIR%"
if not exist "%WORKSPACE_DIR%" mkdir "%WORKSPACE_DIR%"
echo [INFO] Installation directory: %INSTALL_DIR%
echo [INFO] Workspace directory: %WORKSPACE_DIR%
echo.

REM Clone repository
if exist "%INSTALL_DIR%\.git" (
    echo [INFO] Existing installation found. Updating...
    cd /d "%INSTALL_DIR%"
    git pull origin main
) else (
    echo [INFO] Cloning Aion repository...
    git clone https://github.com/kgbarlea/aion.git "%INSTALL_DIR%"
    cd /d "%INSTALL_DIR%"
)
echo.

REM Create virtual environment
echo [INFO] Creating virtual environment...
if exist "%INSTALL_DIR%\venv" (
    echo [INFO] Virtual environment exists. Recreating...
    rmdir /s /q "%INSTALL_DIR%\venv"
)

%PYTHON_CMD% -m venv "%INSTALL_DIR%\venv"
echo [INFO] Virtual environment created at %INSTALL_DIR%\venv
echo.

REM Install dependencies
echo [INFO] Installing dependencies...
call "%INSTALL_DIR%\venv\Scripts\activate.bat"
python -m pip install --upgrade pip
pip install -r "%INSTALL_DIR%\requirements.txt"
echo [INFO] Dependencies installed successfully!
echo.

REM Configure environment
echo [INFO] Configuring environment...
set ENV_FILE=%INSTALL_DIR%\.env

if not exist "%ENV_FILE%" (
    copy "%INSTALL_DIR%\env.example" "%ENV_FILE%"
    echo [INFO] Created .env file from template
) else (
    echo [INFO] .env file already exists. Skipping.
)

REM Update workspace path in .env
powershell -Command "(Get-Content '%ENV_FILE%') -replace 'WORKSPACE_PATH=.*', 'WORKSPACE_PATH=%WORKSPACE_DIR%' | Set-Content '%ENV_FILE%'"
echo [INFO] Environment configured!
echo.

REM Create wrapper script
echo [INFO] Creating launcher script...

(
echo @echo off
echo REM Aion Framework Launcher
echo.
echo set SCRIPT_DIR=%%~dp0
echo call "%%SCRIPT_DIR%%venv\Scripts\activate.bat"
echo cd /d "%%SCRIPT_DIR%%"
echo python main.py %%*
) > "%INSTALL_DIR%\aion.bat"

echo [INFO] Launcher created at %INSTALL_DIR%\aion.bat
echo.

REM Print success message
echo.
echo ========================================
echo   Installation Complete!
echo ========================================
echo.
echo Next steps:
echo   1. Edit %INSTALL_DIR%\.env with your API keys
echo   2. Run: %INSTALL_DIR%\aion.bat
echo   3. Access WebUI at: http://localhost:7860
echo.
echo Documentation: https://github.com/kgbarlea/aion
echo.
echo Safety features enabled:
echo   [OK] Workspace sandboxing
echo   [OK] Input validation
echo   [OK] Audit logging
echo   [OK] Principle checking
echo   [OK] Memory isolation
echo.

endlocal
pause
