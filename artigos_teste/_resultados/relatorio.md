# Relatório da extração

Modelo: `claude-code / respostas.json`  
Chamadas à API: 42 (cache: 0), tokens de entrada: 0, saída: 0

| artigo | ORFs | ok | aviso | erro | tabelas com ORFs |
|---|---|---|---|---|---|
| P1_Liang2021_milho | 10150 | 10021 | 129 | 0 | 2/3 |

## P1_Liang2021_milho
Conferente: 11 decisões da IA revisadas; concordância 91% (10 confirmadas, 0 discordâncias, 1 incertas). Detalhes em conferencia.csv.
**Flags mais comuns nas ORFs:** sem_cromossomo (129)
**Avisos da extração:**
- Data_Sheet_1.xlsx::sORFs: fita deduzida da ordem das coordenadas (start > end = '-')
- Data_Sheet_1.xlsx::sPeptides: colunas de MS detectadas (23); linhas com valor > 0 recebem evidência MS
- Data_Sheet_2.xlsx::supply: anotação GTF/GFF; usada para atribuir Chr/transcrito (sem IA)
- anotação GTF: Chr atribuído a 10021 ORFs; 127 ambíguas (vários cromossomos)
