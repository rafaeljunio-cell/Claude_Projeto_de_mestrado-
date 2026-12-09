# Projeto de mestrado: banco de sORFs e micropeptídeos de plantas (versão Claude Code)

Este repositório tem o portal web (`src/`, React) e o pipeline de captação (`pipeline/`,
Python). Nesta versão, quem lê os artigos é o Claude Code, pela skill `/extrair`.

## Regra principal da captação

A captação **não é generativa**. O Claude Code só:
- responde às perguntas de `trabalho/<artigo>/perguntas.json`, uma de cada vez;
- copia respostas literalmente do texto do artigo, ou escolhe entre as opções dadas;
- quando o valor só existe numa figura (alinhamento, tabela em imagem), lê a figura extraída em
  `trabalho/<artigo>/figuras/` e indica o arquivo; o conferente lê a mesma figura às cegas e o
  `montar` só aceita se as duas leituras forem iguais;
- grava as respostas em `trabalho/<artigo>/respostas.json`.

Nunca escreva linhas em `public/data/` nem nos resultados à mão: quem monta o banco é
`python captacao.py montar`, que descarta qualquer resposta que não esteja no PDF.

## Comandos

- `/extrair` ou `/extrair P1_Liang2021_milho`: captação completa (preparar, responder,
  conferir com o subagente `conferente`, montar).
- `python captacao.py preparar`: gera as perguntas (sem IA).
- `python captacao.py figuras`: lista as respostas lidas de figura para a segunda leitura (sem IA).
- `python captacao.py montar`: aplica as respostas e gera os resultados (sem IA).
- `cd pipeline && python -m pytest -q tests`: testes.

## Onde ficam as coisas

- `pipeline/config.yaml`: pasta do Google Drive, NCBI, código genético.
- `trabalho/`: perguntas, texto, figuras e respostas de cada artigo (não vai para o Git).
- Formatos aceitos na pasta do artigo: PDF (com texto ou escaneado, lido por OCR), docx, txt/md,
  planilhas (xlsx, xls, csv, tsv) e imagens (png, jpg, tif...). OCR usa o tesseract, se instalado.
- Resultados: `_resultados/` dentro da pasta do Drive; dados do site em `public/data/`.
- miPEPs: planilha à parte em `_resultados/mipeps.xlsx` (e `mipeps.csv`, `mipeps_evidencias.csv`),
  uma linha por miPEP com cerca de 24 campos, cada um com trecho, página e veredito do conferente.

O pesquisador escreve em português e prefere textos sem travessão.
