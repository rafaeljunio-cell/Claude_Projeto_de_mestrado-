---
description: Extrai os dados de sORFs/miPEPs dos artigos da pasta do Google Drive respondendo, uma a uma, às perguntas geradas pelo pipeline, e monta os resultados. Use quando o pesquisador pedir para extrair, captar ou processar artigos.
argument-hint: "[artigos separados por vírgula, ou vazio para todos os pendentes]"
allowed-tools: Bash(python captacao.py *) Bash(py captacao.py *) Bash(python3 captacao.py *) Read Write Glob Grep Task Agent
---

# Extração de artigos (captação)

Você faz a captação dos dados, mas **não gera conteúdo**: responde perguntas específicas,
uma por vez, copiando do artigo ou escolhendo entre opções. O código em Python decide o
que entra no banco e descarta qualquer resposta que não esteja literalmente no PDF.

Artigos pedidos: $ARGUMENTS (vazio = todos os pendentes)

## Passo 1: preparar as perguntas (Python, sem IA)

Na raiz do projeto, rode:

```
python captacao.py preparar
```

Se `$ARGUMENTS` não estiver vazio, acrescente `--only $ARGUMENTS`. No Windows, se `python`
não existir, use `py`. A última linha diz quais artigos estão `PENDENTES`. Se nenhum,
pule para o passo 4.

## Passo 2: responder às perguntas de cada artigo pendente

Para cada artigo pendente, leia `trabalho/<artigo>/perguntas.json`. Responda a CADA item
de `perguntas`, na ordem, um de cada vez:

- **literal**: copie a resposta e a frase de onde ela saiu, **exatamente** como estão no
  `contexto` da pergunta. Se o contexto não bastar, procure em `trabalho/<artigo>/texto.md`
  (use Grep). Se a informação não estiver escrita, use `null` nos dois. Nunca use
  conhecimento próprio, nunca resuma, traduza, complete ou corrija o texto.
- **escolha**: responda com **uma** das `opcoes`, exatamente como listada. Para perguntas de
  coluna, olhe o cabeçalho e as linhas de exemplo no `contexto`; se nenhuma coluna contém o
  que se pede, escolha `NENHUMA`.
- **lista** (nomes de ORFs/peptídeos descritos individualmente, como miPEP165a): copie cada
  nome exatamente; lista vazia se o artigo não descreve nenhum individualmente.

Depois da pergunta de nomes, para cada nome encontrado responda os `modelos_orf`, trocando
`<NOME>` pelo nome no `id` e na pergunta, procurando o nome em `texto.md`.

### miPEPs (planilha à parte, máxima precisão)

Se houver a pergunta `mipeps:<artigo>:nomes`, liste só os miPEPs (peptídeos codificados por ORFs
de pri-miRNAs) que **este** trabalho identificou, caracterizou ou testou. miPEPs citados de
outros trabalhos na introdução ou na discussão não entram. Na dúvida, procure o nome em
`texto.md` com Grep e veja se aparece em Resultados, figuras ou Métodos.

Para **cada** miPEP listado, responda **todos** os `modelos_mipep` (25 campos: pri-miRNA,
miRNA maduro, gene MIR, posição da ORF, sequências, tamanho, códon de início, evidência de
tradução, peptídeo sintético, concentração, superexpressão, efeitos no pri-miRNA e no miRNA,
genes-alvo afetados (só os com diferença significativa segundo o artigo) e genes-alvo testados (todos os medidos), fenótipo, função, tecido, condição, localização, mecanismo, especificidade e
conservação). Troque `<NOME>` pelo nome no `id` e na pergunta. Para cada campo:

- procure o nome do miPEP em `texto.md` com Grep e leia o parágrafo inteiro, as legendas de
  figuras e o material suplementar (seção `=====` do arquivo);
- se o campo não estiver no texto, procure nas planilhas (perguntas de tabela) e nas **figuras**
  (veja a seção "Figuras" abaixo). Sequências de miPEPs muitas vezes só aparecem em alinhamentos
  ou tabelas em imagem;
- copie a resposta e a frase completa de onde ela saiu, exatamente como estão. Se os itens de uma
  lista (genes, tecidos) estão em frases diferentes, responda "item1; item2; item3", cada item
  copiado como está no texto;
- a sequência de aminoácidos vai só com as letras, sem espaços nem números;
- se o artigo não informa aquele campo para aquele miPEP, use `null`. Nunca preencha com o
  que vale para outro miPEP do mesmo artigo nem com conhecimento próprio.

O `montar` confere cada resposta no PDF, anota a página, compara tamanho e tradução da
sequência e grava `mipeps.xlsx` (abas miPEPs, Evidências e Campos).

### Figuras, imagens e PDFs escaneados

O `preparar` extrai as figuras de todos os PDFs (principal e suplementares) e as imagens soltas
da pasta para `trabalho/<artigo>/figuras/`, e lista cada uma em `perguntas.json` (`figuras`) e em
`figuras.json`, com a origem, a página, a legenda copiada do texto e o OCR. Páginas sem texto
(PDF escaneado) e artigos que são só imagens já chegam lidos por OCR em `texto.md`, e
`notas_leitura` avisa quando isso acontece.

Quando um valor **só** existe numa figura (sequência num alinhamento, tabela em imagem, rótulo
de gráfico):

1. use o OCR de `figuras.json` só para achar a figura certa;
2. abra a figura com Read e leia o valor você mesmo (o OCR erra letras: não copie dele);
3. responda `{"resposta": "valor lido", "figura": "arquivo.png", "trecho": "legenda copiada do texto"}`;
4. copie só o que está escrito na figura, sem completar nem interpretar. Se a leitura não for
   nítida, use `null`.

Se o valor estiver no texto **e** na figura, use o texto (resposta literal comum). O `montar`
só aceita resposta de figura se o arquivo existir, e exige uma segunda leitura independente
(passo 3).

Para gravar, use o ajudante do pipeline, que confere cada resposta antes de salvar:

```
python -c "import sys; sys.path.insert(0, 'pipeline'); from sorf_pipeline.respostas import save, L, F, N; ..."
```

`L(resposta, trecho)` para texto, `F(resposta, figura, legenda)` para figura, `N` para não
informado. Ele mostra o que não confere ("FORA DO TEXTO", "FIGURA INEXISTENTE") e quantas
perguntas faltam.

Grave `trabalho/<artigo>/respostas.json` neste formato (um objeto por `id`):

```json
{
  "respostas": {
    "campo:P1:species": {"resposta": "Zea mays", "trecho": "frase completa copiada do texto"},
    "tabela:P1:Data_Sheet_1.xlsx::sORFs:tem_orfs": {"escolha": "SIM"},
    "tabela:P1:Data_Sheet_1.xlsx::sORFs:coluna:Start": {"escolha": "start"},
    "orfs:P1:nomes": {"respostas": ["miPEP165a"]},
    "orf:P1:miPEP165a:associated_mirna": {"resposta": "pri-miR165a", "trecho": "..."}
  }
}
```

Não pule perguntas: uma pergunta sem resposta vira NA no banco. Se `respostas.json` já existir
(o `preparar` disse que há perguntas novas), mantenha as respostas que já estão lá e acrescente
só os ids que faltam.

## Passo 3: conferência independente

Antes, rode `python captacao.py figuras` (com `--only` se houver). Ele grava, para cada artigo
com respostas lidas de figura, `trabalho/<artigo>/figuras_conferir.json`: a pergunta e a figura,
**sem** a resposta, para o conferente ler a figura às cegas.

Para cada artigo respondido, chame o subagente **conferente** (ferramenta Agent, também chamada Task), passando
só o nome da pasta `trabalho/<artigo>`. Ele trabalha com contexto limpo, revisa cada
resposta contra o texto e grava `trabalho/<artigo>/conferencia.json`. Não mostre a ele o
seu raciocínio nem diga quais respostas acha duvidosas.

## Passo 4: montar os resultados (Python, sem IA)

Na raiz do projeto, rode:

```
python captacao.py montar
```

(com `--only $ARGUMENTS` se houver). O comando confere cada resposta no PDF, copia as
linhas das planilhas, padroniza, valida (Biopython, NCBI) e grava tudo em `_resultados/`,
na pasta do Drive, e em `public/data/` se `publicar_no_site` estiver ligado.

## Passo 5: relatar

Leia `_resultados/relatorio.md` (o caminho aparece no fim da saída do `montar`) e diga ao
pesquisador, em poucas linhas: quantas sORFs por artigo, quantas ok/aviso/erro, a
concordância do conferente, as respostas descartadas por não estarem no PDF e as
perguntas que ficaram sem resposta. Se houver miPEPs, diga quantos, o status de cada um e
onde está a planilha (`_resultados/mipeps.xlsx`). Lembre que, para o site mostrar os dados novos, é
preciso enviar `public/data/` ao GitHub.
