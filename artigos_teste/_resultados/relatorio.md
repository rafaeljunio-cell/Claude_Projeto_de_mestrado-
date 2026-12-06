# Relatório da extração

Última execução: `claude-code / respostas.json`, 157 perguntas/chamadas (tokens de entrada: 0, saída: 0)

| artigo | ORFs | ok | aviso | erro |
|---|---|---|---|---|
| P1_Liang2021_milho | 10150 | 10021 | 129 | 0 |
| P5_YIXIN2025_Medicago | 52289 | 50251 | 2038 | 0 |

## P1_Liang2021_milho

ORFs: 10150 | ok: 10021 | aviso: 129 | erro: 0 | tabelas com ORFs: 2/3 | captação: claude-code / respostas.json

miPEPs: 2 (ENSRNA049997513-T1, ENSRNA049997089-T1) | ok: 0 | aviso: 2 | erro: 0. Detalhes em P1_Liang2021_milho_mipeps.xlsx.
Conferente: 11 decisões da IA revisadas; concordância 91% (10 confirmadas, 0 discordâncias, 1 incertas). Detalhes em conferencia.csv.
**Flags mais comuns nas ORFs:** sem_cromossomo (129)
**Avisos da extração:**
- Data_Sheet_1.xlsx::sORFs: fita deduzida da ordem das coordenadas (start > end = '-')
- Data_Sheet_1.xlsx::sPeptides: colunas de MS detectadas (23); linhas com valor > 0 recebem evidência MS
- Data_Sheet_2.xlsx::supply: anotação GTF/GFF; usada para atribuir Chr/transcrito (sem IA)
- anotação GTF: Chr atribuído a 10021 ORFs; 127 ambíguas (vários cromossomos)


## P5_YIXIN2025_Medicago

ORFs: 52289 | ok: 50251 | aviso: 2038 | erro: 0 | tabelas com ORFs: 3/8 | captação: claude-code / respostas.json

Conferente: 27 decisões da IA revisadas; concordância 78% (21 confirmadas, 0 discordâncias, 6 incertas). Detalhes em conferencia.csv.
**Flags mais comuns nas ORFs:** inicio_nao_aug_traduzido_literal (38568), acima_de_small_orf (2038)


