# Installation Script for Meeting Steward A2A
# Run this script after creating and activating your virtual environment

Write-Host "Meeting Steward A2A - Installation Script" -ForegroundColor Cyan
Write-Host "=========================================" -ForegroundColor Cyan
Write-Host ""

# Check if virtual environment is activated
if ($env:VIRTUAL_ENV) {
    Write-Host "✓ Virtual environment detected: $env:VIRTUAL_ENV" -ForegroundColor Green
} else {
    Write-Host "⚠ Warning: Virtual environment not detected" -ForegroundColor Yellow
    Write-Host "Please activate your virtual environment first:" -ForegroundColor Yellow
    Write-Host "  .\venv\Scripts\Activate" -ForegroundColor White
    Write-Host ""
    $continue = Read-Host "Continue anyway? (y/n)"
    if ($continue -ne 'y') {
        exit
    }
}

Write-Host ""
Write-Host "Step 1: Upgrading pip..." -ForegroundColor Cyan
python -m pip install --upgrade pip

Write-Host ""
Write-Host "Step 2: Installing dependencies from requirements.txt..." -ForegroundColor Cyan
pip install -r requirements.txt

Write-Host ""
Write-Host "Step 3: Installing development dependencies (optional)..." -ForegroundColor Cyan
$installDev = Read-Host "Install development dependencies (pytest, black, etc.)? (y/n)"
if ($installDev -eq 'y') {
    pip install -r requirements-dev.txt
}

Write-Host ""
Write-Host "=========================================" -ForegroundColor Cyan
Write-Host "Installation Complete!" -ForegroundColor Green
Write-Host ""
Write-Host "Next Steps:" -ForegroundColor Cyan
Write-Host "1. Configure .env file: Copy-Item .env.example .env" -ForegroundColor White
Write-Host "2. Edit .env and add your HF_TOKEN" -ForegroundColor White
Write-Host "3. Start Ollama: ollama serve" -ForegroundColor White
Write-Host "4. Pull model: ollama pull llama3.2" -ForegroundColor White
Write-Host "5. Test: python scripts/run_text_meeting.py data/sample_transcript.txt" -ForegroundColor White
Write-Host "6. Launch UI: streamlit run ui/streamlit_app.py" -ForegroundColor White
Write-Host ""
