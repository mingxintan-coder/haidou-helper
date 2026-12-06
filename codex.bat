@echo off
cd /d "%~dp0"
python haidou_helper.py --codex
if errorlevel 1 pause
