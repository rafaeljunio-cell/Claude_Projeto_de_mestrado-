# Pipeline de captação (Claude Code no seu computador)

O pipeline lê uma pasta do Google Drive com os artigos (PDF e material suplementar) e
monta o banco de sORFs/miPEPs. Quem lê os artigos é o **Claude Code**, mas ele não gera
conteúdo: só responde perguntas específicas, campo por campo e coluna por coluna, e o
código descarta qualquer resposta que não esteja no PDF.

## Como a captação funciona

```
 pasta do Drive ──► 1. preparar ──► 2. /extrair no Claude Code ──► 3. montar ──► _resultados/ e site
 (PDF, planilhas)    (Python)        responde às perguntas            (Python)
                     gera as         uma a uma + subagente            confere no PDF, copia as
                     perguntas       conferente revisa                linhas, valida, publica
```

| Passo | Quem faz | O que faz |
|---|---|---|
| `python captacao.py preparar` | Python, sem IA | Lê o PDF e as planilhas e escreve `trabalho/<artigo>/perguntas.json`: uma pergunta por campo do artigo (com só os parágrafos relevantes), uma pergunta por coluna do banco em cada planilha (com o cabeçalho, linhas de exemplo e as opções possíveis) e a pergunta dos nomes de ORFs citadas no texto |
| `/extrair` | Claude Code | Responde a cada pergunta: copia o trecho literal, escolhe um cabeçalho que existe (ou NENHUMA) ou lista nomes copiados. Grava `respostas.json`. Depois chama o subagente **conferente**, com contexto limpo, que revisa cada resposta e grava `conferencia.json` |
| `python captacao.py montar` | Python, sem IA | Confere cada resposta no PDF (a que não estiver lá palavra por palavra vira NA), confere o conteúdo das colunas escolhidas, copia todas as linhas das planilhas, cruza com o GTF, padroniza, valida (Biopython, NCBI) e grava os resultados |

DOI e códigos de acesso saem por expressão regular, e as linhas das planilhas são copiadas
pelo código: o Claude Code nunca escreve uma linha do banco.

### Validação das sequências (Biopython)

Tradução nt→aa, códons de parada e complemento reverso usam o **Biopython**
(Cock et al., 2009, *Bioinformatics* 25:1422), com a tabela de código genético do
NCBI escolhida em `tabela_genetica` no `config.yaml` (1 = padrão; 11 = plastídeos;
4 = mitocôndria de fungos). Um códon inicial near-cognate (CUG, GUG, ACG...) é lido
como metionina, como acontece no início da tradução.

### Conferências no NCBI (Biopython: Bio.Entrez e Bio.SeqIO)

Com `conferir_ncbi: true` e `ncbi_email` preenchido no `config.yaml`, cada artigo é
conferido nas bases do NCBI, sem IA:

| O que | Base | Resultado |
|---|---|---|
| Espécie extraída | NCBI Taxonomy | TaxID, nome oficial, linhagem e reino (planta ou fungo) em `artigos.csv`; aviso se a espécie não existe ou não é planta nem fungo |
| DOI | PubMed | PMID em `artigos.csv`; erro se o título extraído diferir do PubMed; a citação é completada pelo PubMed quando o artigo não traz uma impressa |
| Acessos citados (GSE, SRR/SRP, PRJNA...) | GEO, SRA, BioProject | erro se o acesso não existir. PXD/MSV (PRIDE, MassIVE) não são do NCBI e não são conferidos |
| Sequência de cada ORF sem íntron | Nucleotide, na montagem do artigo | com `assembly_ncbi: GCF_...` no `meta.yaml`, compara a sequência nas coordenadas; acusa fita trocada ou coordenada errada. Como o NCBI guarda versões antigas dos genomas, a conferência é feita na mesma versão usada pelo artigo |

O NCBI exige um e-mail de contato e limita a 3 consultas por segundo; com a chave
gratuita (`ncbi_api_key`, criada em ncbi.nlm.nih.gov/account), sobe para 10.
`ncbi_max_sequencias` limita quantas ORFs de cada artigo são conferidas no genoma.

### Conferente (segunda opinião)

O subagente `conferente` (`.claude/agents/conferente.md`) recebe só a pasta do artigo,
sem o raciocínio da captação, e responde CONFIRMA, DISCORDA ou INCERTO para cada resposta.
As discordâncias viram aviso no relatório e vão para `conferencia.csv`, e o relatório mostra
a concordância por artigo. Como os dois são o mesmo modelo (Claude), a independência é de
contexto, não de família de modelo: a referência para medir acerto continua sendo o
padrão-ouro curado à mão.

## Instalação (uma vez só)

1. **Python 3.10 ou mais novo**: https://www.python.org/downloads/ (no Windows, marque
   "Add Python to PATH" na instalação).
2. **Claude Code**: no Windows, abra o PowerShell e rode `irm https://claude.ai/install.ps1 | iex`
   (no Mac/Linux: `curl -fsSL https://claude.ai/install.sh | bash`). Depois rode `claude` uma
   vez para entrar na sua conta. O Claude Code precisa de um plano pago do Claude ou de
   créditos da API.
3. **Google Drive para computador**: https://www.google.com/drive/download/
4. **Este repositório**: GitHub Desktop ou Code → Download ZIP.
5. Dê dois cliques em **`instalar.bat`** (ou `./instalar.sh`): instala as bibliotecas,
   incluindo o Biopython, e confere se o Claude Code está instalado.
6. **OCR (opcional, recomendado)**: para ler PDFs escaneados, artigos em imagem e o texto
   das figuras, instale o Tesseract (Windows: https://github.com/UB-Mannheim/tesseract/wiki,
   marque "Add to PATH"; Mac: `brew install tesseract`; Linux: `apt install tesseract-ocr`).
   Sem ele, as figuras são extraídas mesmo assim e o Claude Code as lê como imagem.

## Uso

1. No Google Drive, crie uma pasta para os artigos e, dentro dela, **uma subpasta por
   artigo** com o PDF e os arquivos suplementares:

   ```
   Meu Drive/Mestrado/artigos/
   ├── P1_Liang2021_milho/
   │   ├── fpls-12-695439.pdf        # o maior PDF é tratado como o artigo
   │   ├── Data_Sheet_1.xlsx
   │   ├── Data_Sheet_2.xlsx
   │   └── meta.yaml                 # opcional: artigo, DOI, species, genome_version, assembly_ncbi
   └── P2_.../
   ```

2. Abra `pipeline/config.yaml` num editor de texto e ajuste `pasta_artigos` para essa pasta
   (e `ncbi_email`, para as conferências no NCBI).
3. Dê dois cliques em **`extrair.bat`** (ou `./extrair.sh`). O Claude Code abre nesta pasta
   e roda `/extrair`. Para só alguns artigos: `extrair.bat P1_Liang2021_milho`.
   Também dá para abrir o Claude Code na pasta do projeto e digitar `/extrair`.

O Claude Code pode pedir sua aprovação para alguns passos; o `.claude/settings.json`
já libera os comandos da captação e a pasta `trabalho/`.

Os resultados ficam em `_resultados/`, dentro da própria pasta do Drive:

| Arquivo | Conteúdo |
|---|---|
| `relatorio.md` | resumo por artigo: ORFs, ok/aviso/erro, concordância do conferente, respostas descartadas |
| `sorfs.csv` | as ORFs extraídas, nas 57 colunas do banco |
| `qc.csv` | status de validação e nível de evidência de cada ORF |
| `revisao.csv` | só os registros com erro, para revisar à mão |
| `conferencia.csv` | cada resposta e o veredito do conferente (CONFIRMA, DISCORDA, INCERTO) |
| `artigos.csv` | um resumo por artigo, com PMID, TaxID e reino quando o NCBI está ligado |
| `termos_nao_mapeados.csv` | termos que o vocabulário ainda não conhece |
| `<artigo>/extracao.json` | trilha de auditoria: cada resposta e o trecho de onde saiu |

As perguntas e as respostas de cada artigo ficam em `trabalho/<artigo>/` (`perguntas.json`,
`respostas.json`, `conferencia.json`). Rodar de novo só refaz os artigos cujos arquivos mudaram.

Com `publicar_no_site: true`, os dados também vão para `public/data/`. Para o site
mostrar, envie essas mudanças ao GitHub (no GitHub Desktop: Commit e Push).

## Medir a taxa de acerto

Cure à mão alguns artigos e compare:

```bash
python captacao.py evaluate --pred <_resultados>/sorfs.csv --gold curadoria_manual.csv --out avaliacao
```

## Outros comandos

```bash
python captacao.py preparar --only P1_Liang2021_milho     # gera as perguntas de um artigo
python captacao.py preparar --force                       # refaz as perguntas mesmo sem mudanças
python captacao.py montar --only P1_Liang2021_milho       # monta só um artigo
python captacao.py qc --csv public/data/sorfs.csv --out output/qc_banco   # valida um CSV, sem IA
cd pipeline && python -m pytest -q tests                  # testes
```

## Limites conhecidos

* PDFs escaneados sem camada de texto não são lidos (passe OCR antes).
* Tabelas que estão só como imagem no PDF não são lidas; use a planilha suplementar.
* `orf_type` fica vazio quando o artigo não classifica as ORFs (ex.: chama todas de "sORF").
