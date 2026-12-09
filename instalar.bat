@echo off
chcp 65001 >nul
echo === Instalando o pipeline de captacao (uma vez so) ===
cd /d "%~dp0pipeline"
where py >nul 2>nul && (set PY=py) || (set PY=python)
%PY% -m pip install -r requirements.txt
if errorlevel 1 (
  echo.
  echo Nao consegui instalar. Confira se o Python esta instalado: https://www.python.org/downloads/
  echo Na instalacao, marque a opcao "Add Python to PATH".
  pause & exit /b 1
)
echo.
where claude >nul 2>nul || (
  echo O Claude Code nao esta instalado. No PowerShell, rode:
  echo     irm https://claude.ai/install.ps1 ^| iex
  echo Depois abra um terminal novo, rode "claude" uma vez para entrar na sua conta e use extrair.bat.
  pause & exit /b 1
)
where tesseract >nul 2>nul || echo Opcional: instale o Tesseract (OCR) para ler PDFs escaneados e figuras: https://github.com/UB-Mannheim/tesseract/wiki
echo Pronto. Edite pipeline\config.yaml com a pasta do Google Drive e use extrair.bat
pause
