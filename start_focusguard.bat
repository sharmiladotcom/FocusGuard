@echo off

cd /d "%~dp0"

title FocusGuard - Intelligent Study Assistant

if not exist ".venv\Scripts\python.exe" (
    echo Virtual environment not found.
    pause
    exit /b 1
)

".venv\Scripts\python.exe" gui.py

if errorlevel 1 (
    echo FocusGuard encountered an error.
    pause
)