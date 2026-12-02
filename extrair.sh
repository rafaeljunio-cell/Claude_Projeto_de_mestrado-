#!/usr/bin/env bash
# Abre o Claude Code nesta pasta e inicia a captação (/extrair).
# Para só alguns artigos: ./extrair.sh P1_Liang2021_milho,P2_outro
cd "$(dirname "$0")"
claude "/extrair $*"
