@echo off
chcp 65001 >nul
title PLAY THE GAME - reset admin password
cd /d %~dp0
echo.
echo   PLAY THE GAME  -  admin password reset
echo   (close the server window first)
echo.
python reset-admin-password.py
if errorlevel 1 (
  echo.
  echo   Python not found. Install Python 3.10+ from python.org
  pause
)
