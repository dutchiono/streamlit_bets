# IonoI Bets Streamlit App Launcher
Write-Host "🚀 Launching IonoI Bets Streamlit App..." -ForegroundColor Green
Write-Host ""

# Check if Python is installed
try {
    $pythonVersion = python --version 2>&1
    Write-Host "✅ Python found: $pythonVersion" -ForegroundColor Green
} catch {
    Write-Host "❌ Python is not installed or not in PATH" -ForegroundColor Red
    Write-Host "Please install Python 3.8+ from https://python.org" -ForegroundColor Yellow
    Read-Host "Press Enter to exit"
    exit 1
}

# Check if requirements are installed
Write-Host "📦 Checking dependencies..." -ForegroundColor Blue
try {
    $streamlitInstalled = pip show streamlit 2>&1
    if ($LASTEXITCODE -eq 0) {
        Write-Host "✅ Dependencies already installed" -ForegroundColor Green
    } else {
        throw "Streamlit not found"
    }
} catch {
    Write-Host "📥 Installing dependencies..." -ForegroundColor Yellow
    pip install -r requirements.txt
    if ($LASTEXITCODE -ne 0) {
        Write-Host "❌ Failed to install dependencies" -ForegroundColor Red
        Read-Host "Press Enter to exit"
        exit 1
    }
}

# Check if config.env exists and has API key
if (-not (Test-Path "config.env")) {
    Write-Host "⚠️  config.env not found. Creating template..." -ForegroundColor Yellow
    @"
GEMINI_API_KEY=your_api_key_here
DEBUG=false
LOG_LEVEL=INFO
"@ | Out-File -FilePath "config.env" -Encoding UTF8

    Write-Host ""
    Write-Host "📝 Please edit config.env and add your Gemini API key" -ForegroundColor Yellow
    Write-Host ""
}

# Launch the app
Write-Host "🚀 Starting Streamlit app..." -ForegroundColor Green
Write-Host "📱 The app will open in your browser" -ForegroundColor Blue
Write-Host "🔑 Make sure to set your Gemini API key in config.env" -ForegroundColor Yellow
Write-Host ""
Write-Host "Press Ctrl+C to stop the app" -ForegroundColor Cyan
Write-Host ""

streamlit run app.py

Read-Host "Press Enter to exit"
