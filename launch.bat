@echo off
echo 🚀 Launching IonoI Bets Streamlit App...
echo.

REM Check if Python is installed
python --version >nul 2>&1
if errorlevel 1 (
    echo ❌ Python is not installed or not in PATH
    echo Please install Python 3.8+ from https://python.org
    pause
    exit /b 1
)

REM Check if requirements are installed
echo 📦 Checking dependencies...
pip show streamlit >nul 2>&1
if errorlevel 1 (
    echo 📥 Installing dependencies...
    pip install -r requirements.txt
    if errorlevel 1 (
        echo ❌ Failed to install dependencies
        pause
        exit /b 1
    )
)

REM Check if config.env exists and has API key
if not exist "config.env" (
    echo ⚠️  config.env not found. Creating template...
    echo GEMINI_API_KEY=your_api_key_here > config.env
    echo DEBUG=false >> config.env
    echo LOG_LEVEL=INFO >> config.env
    echo.
    echo 📝 Please edit config.env and add your Gemini API key
    echo.
)

REM Launch the app
echo 🚀 Starting Streamlit app...
echo 📱 The app will open in your browser
echo 🔑 Make sure to set your Gemini API key in config.env
echo.
echo Press Ctrl+C to stop the app
echo.

streamlit run app.py

pause
