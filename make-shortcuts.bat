@echo off
setlocal
cd /d "%~dp0"
set "PY="
call :try py -3
if not defined PY call :try python
if not defined PY call :try "%USERPROFILE%\anaconda3\python.exe"
if not defined PY call :try "%USERPROFILE%\miniconda3\python.exe"
if not defined PY call :try "%LOCALAPPDATA%\anaconda3\python.exe"
if not defined PY call :try "%ProgramData%\anaconda3\python.exe"
if not defined PY call :try "C:\Python313\python.exe"
if not defined PY call :try "C:\Python312\python.exe"
if not defined PY (
  echo Could not find Python. Install it from python.org, then run this again.
  pause
  exit /b 1
)
%PY% "%~dp0make_shortcuts.py"
echo.
pause
exit /b 0

:try
%* -c "import sys" >nul 2>&1 && set "PY=%*"
exit /b 0
