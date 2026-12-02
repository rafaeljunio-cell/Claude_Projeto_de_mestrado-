@echo off
chcp 65001 >nul
rem Abre o Claude Code nesta pasta e inicia a captacao (/extrair).
rem Para so alguns artigos: extrair.bat P1_Liang2021_milho,P2_outro
cd /d "%~dp0"
claude "/extrair %*"
