Write-Host "Building AutoDuck executable..." -ForegroundColor Green
Write-Host ""

# Activate virtual environment
& ".\.venv\Scripts\Activate.ps1"

# Clean previous builds
if (Test-Path "dist") { Remove-Item -Recurse -Force "dist" }
if (Test-Path "build") { Remove-Item -Recurse -Force "build" }

# Build the executable
Write-Host "Running PyInstaller..." -ForegroundColor Yellow
pyinstaller AutoDuck.spec

# Check if build was successful
if (Test-Path "dist\AutoDuck.exe") {
    Write-Host ""
    Write-Host "✓ Build successful!" -ForegroundColor Green
    Write-Host "Executable created at: dist\AutoDuck.exe" -ForegroundColor Cyan
    Write-Host ""
    Write-Host "You can now run: .\dist\AutoDuck.exe" -ForegroundColor Yellow
} else {
    Write-Host ""
    Write-Host "✗ Build failed!" -ForegroundColor Red
    Write-Host "Check the output above for errors." -ForegroundColor Yellow
}

Read-Host "Press Enter to continue"