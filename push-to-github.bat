@echo off
REM ============================================================
REM  PLAY THE GAME — push به GitHub (ویندوز)
REM  روی این فایل دابل‌کلیک کن
REM ============================================================
setlocal enabledelayedexpansion
chcp 65001 >nul

echo ============================================================
echo   PLAY THE GAME - آپلود به GitHub
echo ============================================================
echo.

REM بررسی git
where git >nul 2>nul
if errorlevel 1 (
  echo [X] git نصب نیست.
  echo     از https://git-scm.com/download/win نصب کن ^(گزینه "Git from the command line" را انتخاب کن^)
  echo.
  pause
  exit /b 1
)

REM ساخت فایل بازی اگر نبود
if not exist "public\play-the-game.html" (
  echo [*] ساخت فایل بازی...
  python scripts\build.py
)

echo.
set /p GHUSER=نام کاربری GitHub: 
if "%GHUSER%"=="" (
  echo [X] نام کاربری خالی است.
  pause
  exit /b 1
)

set /p GHREPO=نام ریپو ^{پیش‌فرض: play-the-game^}: 
if "%GHREPO%"=="" set GHREPO=play-the-game

set REMOTE=https://github.com/%GHUSER%/%GHREPO%.git
echo.
echo [*] ریپو: %REMOTE%
echo.

REM git init
if not exist ".git" (
  git init -q
  git branch -M main >nul 2>nul
)

git config user.name "%GHUSER%"
git config user.email "%GHUSER%@users.noreply.github.com"

REM .gitignore
(
echo # دادهٔ واقعی - هرگز به گیت نرود
echo data/*
echo !data/.gitkeep
echo.
echo *.sqlite3
echo *.sqlite3-wal
echo *.sqlite3-shm
echo.
echo # پایتون
echo __pycache__/
echo *.py[cod]
echo .venv/
echo venv/
echo.
echo # سیستم / ادیتور
echo .DS_Store
echo Thumbs.db
echo .vscode/
echo .idea/
echo *.log
echo *.zip
) > .gitignore

if not exist "data" mkdir data
type nul > data\.gitkeep

git add -A
git diff --cached --quiet
if errorlevel 1 (
  git commit -q -m "PLAY THE GAME v9 - panel karbar, hazf ghavanin/pishnamayesh, amadeh Docker"
  echo [OK] commit sakhte shod.
) else (
  echo [*] taghiri baraye commit nist.
)

git remote get-url origin >nul 2>nul
if errorlevel 1 (
  git remote add origin %REMOTE%
) else (
  git remote set-url origin %REMOTE%
)

echo.
echo ============================================================
echo  GitHub digar "ramz hesab" ra nemipazirad; yek TOKEN lazem dari:
echo.
echo   1. Boro: https://github.com/settings/tokens/new
echo   2. Note: ptg-deploy   .   Expiration: 90 days
echo   3. Scope ra tik bezan:  [x] repo
echo   4. Generate token -^> reshte-ye ghp_... ra copy kon
echo.
echo  Vaghti porside shod:
echo    Username: %GHUSER%
echo    Password: ^<token ghp_...^> ra paste kon
echo ============================================================
echo.
set /p GO=Edame midahi? ^(y/n^): 
if /i not "%GO%"=="y" (
  echo Laghv shod.
  pause
  exit /b 0
)

git push -u origin main

echo.
echo ============================================================
echo  TAMAM! Repo: https://github.com/%GHUSER%/%GHREPO%
echo.
echo  GHADAM-E BAD:
echo   1. Actions -^> workflow bayad sabz shavad (~3 daghighe)
echo   2. Packages -^> play-the-game -^> Package settings -^> Change visibility -^> Public
echo   3. Altare -^> Create app -^> Docker image -^>
echo        ghcr.io/%GHUSER%/play-the-game:latest
echo        Port=8000  .  Data folder=/data  .  SECRET_KEY=...
echo ============================================================
echo.
pause
