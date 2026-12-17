@echo off
chcp 65001 >nul
cd /d "%~dp0"
py -3 relatorio_torre.py torre-esctp
if errorlevel 9009 python relatorio_torre.py torre-esctp
echo.
pause
