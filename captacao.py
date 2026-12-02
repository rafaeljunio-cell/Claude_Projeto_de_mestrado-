"""Atalho para o pipeline a partir da raiz do projeto (usado pelo Claude Code).

    python captacao.py preparar   # passo 1: gera as perguntas em trabalho/
    python captacao.py montar     # passo 3: aplica as respostas e gera os resultados
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "pipeline"))

from sorf_pipeline.cli import main  # noqa: E402

if __name__ == "__main__":
    main()
