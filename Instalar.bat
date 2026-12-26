@echo off
chcp 65001 >nul
title Instalar la mesa de trading
cd /d "%~dp0"
set "PY="
python -c "import sys; sys.exit(sys.version_info < (3, 9))" >nul 2>nul && set "PY=python"
if not defined PY py -3 -c "import sys; sys.exit(sys.version_info < (3, 9))" >nul 2>nul && set "PY=py -3"
if not defined PY (
  echo No encuentro Python 3.9 o mas nuevo.
  echo Instalalo desde https://www.python.org/downloads/ marcando "Add python.exe to PATH" y vuelve a abrir este archivo.
  pause
  exit /b 1
)
%PY% instalar.py %*
pause
