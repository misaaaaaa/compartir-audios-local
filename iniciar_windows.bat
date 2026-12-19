@echo off
cd /d "%~dp0"
where py >nul 2>nul && (py servidor_archivos.py %*) || (python servidor_archivos.py %*)
pause
