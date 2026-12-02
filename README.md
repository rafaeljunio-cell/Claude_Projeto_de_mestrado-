# Claude Projeto de Mestrado: Banco Integrado de sORFs

> **Banco de dados e portal web de pequenos ORFs (sORFs) e micropeptídeos de plantas, incluindo miPEPs, montado automaticamente a partir de artigos científicos e seus materiais suplementares.**

---

## 🔬 Visão Geral

O projeto tem duas partes que trabalham juntas:

1. **Captação com o Claude Code (`pipeline/` e `.claude/`).** O Claude Code lê os artigos de uma pasta do Google Drive respondendo a perguntas específicas, campo a campo e coluna a coluna; o código em Python confere cada resposta no PDF, copia as linhas das planilhas, padroniza tudo nas mesmas 57 colunas, valida (Biopython, NCBI) e publica os dados em `public/data/`. Roda no seu computador, quando você quiser.
2. **Portal web (`src/`).** Site 100% estático que mostra todas as sORFs de todos os artigos numa única tabela:
   * busca livre e filtros por artigo, espécie, tipo de sORF, evidência e status da validação;
   * seletor das 57 colunas com explicação de cada uma;
   * ficha completa de cada sORF, com sequências para copiar, link para o DOI e os alertas da validação;
   * painel de resumo com contagens por artigo, espécie, tipo, evidência e tamanho do peptídeo;
   * página "Sobre" com o método e a lista de artigos incluídos.

---

## 🏛️ Estrutura

```
Claude_Projeto_de_mestrado-/
├── articles/                 # um diretório por artigo: paper.pdf, supplementary/, meta.yaml
├── pipeline/                 # extração automática (Python); veja pipeline/README.md
├── output/                   # relatórios de cada extração (qc, revisão, trilha de auditoria)
├── public/data/
│   ├── sorfs.csv             # o banco: todas as sORFs, 57 colunas
│   ├── artigos.csv           # um resumo por artigo (título, citação, DOI, espécie, genoma)
│   └── qc.csv                # resultado da validação automática de cada sORF
├── src/                      # portal React + TypeScript + Tailwind
│   ├── components/           # Header, DataTable, DetailModal, SummaryDashboard, AboutPage...
│   ├── utils/                # leitura dos CSVs e definições das colunas
│   └── types/sorf.ts
└── .github/workflows/        # extract.yml (extração) e deploy.yml (publicação do site)
```

---

## 📋 Colunas do banco (`sorfs.csv`)

| Categoria | Colunas |
| :--- | :--- |
| **Identificação** | `chave`, `artigo`, `original_orf_id`, `original_orf_name`, `orf_name`, `orf_id`, `associated_peptide_id`, `original_sequence` |
| **Classificação** | `orf_type`, `orf_subtype`, `original_orf_type`, `age`, `conservation`, `Kozak`, `signal_peptide`, `start_codon` |
| **Coordenadas** | `Chr`, `Start`, `End`, `Strand`, `original_genome_version`, `anotation_score` |
| **Sequências** | `aa_orf_length`, `nt_transcript_length`, `aa_orf_sequence`, `nt_orf_sequence` |
| **Anotação Gênica** | `gene_id`, `gene_name`, `gene_biotype`, `transcript_id`, `transcript_name`, `transcript_biotype`, `all_genes`, `all_transcripts`, `all_gene_names`, `rnacentral_id` |
| **Evidências** | `evidence`, `original_evidence`, `tissue_or_cell`, `pif_hbp`, `cif_hbp`, `dropoff_hbp`, `pif_ribocrypt`, `cif_ribocrypt`, `dropoff_ribocrypt`, `functional_information` |
| **Artigo** | `paper_title`, `paper_citation`, `DOI`, `paper_link`, `source`, `data_source`, `expression_group`, `simultaneous_expression` |

O site acrescenta, a partir de `artigos.csv` e `qc.csv`, as colunas `species`, `status_qc` e `nivel_evidencia`.

---

## 🤖 Adicionar artigos

A captação roda **no seu computador**, com o **Claude Code**, lendo uma pasta do Google
Drive. Ela não é generativa: cada campo é uma pergunta específica, a resposta precisa ser
copiada literalmente do artigo, e o código descarta o que não estiver no PDF. Um subagente
conferente revisa cada resposta.

1. Uma vez só: instale Python, Claude Code e Google Drive para computador, e dê dois cliques em `instalar.bat`.
2. Em `pipeline/config.yaml`, aponte `pasta_artigos` para a pasta do Drive (uma subpasta por artigo).
3. Dê dois cliques em `extrair.bat` (ou abra o Claude Code aqui e digite `/extrair`).
4. Os resultados ficam em `_resultados/` no Drive. Para atualizar o site, envie `public/data/` ao GitHub.

Detalhes em [`pipeline/README.md`](pipeline/README.md).

---

## ⚙️ Rodar o site no computador

Requer **Node.js 18+**:

```bash
git clone https://github.com/rafaeljunio-cell/Claude_Projeto_de_mestrado-.git
cd Claude_Projeto_de_mestrado-
npm install
npm run dev        # http://localhost:3000
npm run build      # versão estática em dist/
```

---

## 🚀 Publicação

O workflow `deploy.yml` publica o site no **GitHub Pages** a cada push na `main` e depois de cada extração
(Settings → Pages → Source: GitHub Actions). Em repositório privado, o GitHub Pages exige o plano GitHub Pro,
gratuito para estudantes pelo GitHub Student Developer Pack.

---

## 👤 Autoria e Pesquisa

- **Rafael Junio Alves**: *Desenvolvimento & Curadoria Genômica*
- **Afiliação:** Universidade Tecnológica Federal do Paraná (UTFPR), Mestrado em Bioinformática

---

*Licenciado para uso acadêmico e de pesquisa biológica.*
