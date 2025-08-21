# PowerShell script to run Core_db setup using Windows venv

Write-Host "Setting up Core_db collections using Windows venv..." -ForegroundColor Green
Write-Host ""

# Change to script directory
Set-Location $PSScriptRoot

Write-Host "Activating virtual environment..." -ForegroundColor Yellow
& "venv\Scripts\Activate.ps1"

Write-Host "Running Core_db setup script..." -ForegroundColor Yellow
& "venv\Scripts\python.exe" "scripts\setup_core_db_collections.py"

Write-Host ""
Write-Host "Core_db setup completed!" -ForegroundColor Green
Read-Host "Press Enter to continue"