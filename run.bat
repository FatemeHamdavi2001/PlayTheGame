@echo off
chcp 65001 >nul
title PLAY THE GAME
cd /d %~dp0
echo.
echo   PLAY THE GAME  -  starting server...
echo.
echo   Website :  http://localhost:8000
echo   Admin   :  http://localhost:8000/admin
echo   Admin password:  one-time first-start log, or configured ADMIN_PASSWORD
echo.
if not defined PORT set PORT=8000
if not defined SECRET_KEY set SECRET_KEY=ptg-local-secret-change-me
python run.py
if errorlevel 1 (
  echo.
  echo   Python not found or error happened.
  echo   Install Python 3.10+ from python.org and try again.
  pause
)
