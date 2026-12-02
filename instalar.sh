#!/usr/bin/env bash
# Instala o pipeline (uma vez só) no Mac ou Linux.
set -e
cd "$(dirname "$0")/pipeline"
python3 -m pip install -r requirements.txt
command -v claude >/dev/null || { echo "Instale o Claude Code: curl -fsSL https://claude.ai/install.sh | bash"; exit 1; }
echo "Pronto. Edite pipeline/config.yaml com a pasta do Google Drive e rode ./extrair.sh"
