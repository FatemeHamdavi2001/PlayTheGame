@echo off
chcp 65001 >nul
title PLAY THE GAME
cd /d %~dp0
echo.
echo   PLAY THE GAME  -  starting server...
echo.
echo   Website :  http://localhost:8000
echo   Admin   :  http://localhost:8000/admin
echo   If SECRET_KEY is unset, run.py creates a random in-memory key for this run.
echo   Set a private, stable SECRET_KEY to keep sessions valid after restart.
echo.
if not defined PORT set PORT=8000
python run.py
if errorlevel 1 (
  echo.
  echo   Python not found or error happened.
  echo   Install Python 3.10+ from python.org and try again.
  pause
)
