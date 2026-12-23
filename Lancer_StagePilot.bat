@echo off
chcp 65001 >nul
cd /d "%~dp0"
title StagePilot AI
if not exist ".venv\Scripts\python.exe" (
  echo Premiere utilisation : installation en cours. Cela peut prendre plusieurs minutes.
  py -3 -m venv .venv 2>nul || python -m venv .venv
  if not exist ".venv\Scripts\python.exe" (
    echo Python est introuvable. Installez Python 3.12 ou plus recent depuis https://www.python.org/downloads/
    echo Cochez "Add python.exe to PATH" pendant l'installation, puis relancez ce fichier.
    pause
    exit /b 1
  )
)
".venv\Scripts\python.exe" -c "import sys; sys.exit(sys.version_info < (3, 12))"
if errorlevel 1 (
  echo Cette version de Python est trop ancienne. Installez Python 3.12 ou plus recent depuis https://www.python.org/downloads/
  echo Supprimez ensuite le dossier .venv, puis relancez ce fichier.
  pause
  exit /b 1
)
if not exist ".venv\installation_ok.txt" (
  ".venv\Scripts\python.exe" -m pip install --upgrade pip
  ".venv\Scripts\python.exe" -m pip install -r requirements.txt
  if errorlevel 1 (
    echo L'installation a echoue. Verifiez votre connexion Internet, puis relancez ce fichier.
    pause
    exit /b 1
  )
  echo ok> ".venv\installation_ok.txt"
)
echo StagePilot AI va s'ouvrir dans votre navigateur. Gardez cette fenetre ouverte.
".venv\Scripts\python.exe" -m streamlit run app\main.py
pause
