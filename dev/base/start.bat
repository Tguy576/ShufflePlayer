@echo off
cd /d "%~dp0"
title Shuffle Player
set PY=python
where py >nul 2>nul && set PY=py
echo Checking that Flask and Waitress are installed...
%PY% -m pip install -r requirements.txt --quiet --disable-pip-version-check
%PY% server.py
pause
