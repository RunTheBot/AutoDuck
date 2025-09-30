@echo off
echo Building AutoDuck executable...
echo.

REM Activate virtual environment
call .venv\Scripts\activate.bat

REM Clean previous builds
if exist "dist" rmdir /s /q dist
if exist "build" rmdir /s /q build

REM Build the executable
echo Running PyInstaller...
pyinstaller AutoDuck.spec

REM Check if build was successful
if exist "dist\AutoDuck.exe" (
    echo.
    echo ✓ Build successful!
    echo Executable created at: dist\AutoDuck.exe
    echo.
    echo You can now run: dist\AutoDuck.exe
) else (
    echo.
    echo ✗ Build failed!
    echo Check the output above for errors.
)

pause