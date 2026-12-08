# Relatório da extração

Última execução: `claude-code / respostas.json`, 730 perguntas/chamadas (tokens de entrada: 0, saída: 0)

| artigo | ORFs | ok | aviso | erro |
|---|---|---|---|---|
| P10_Guo2024_alamo | 1 | 1 | 0 | 0 |
| P11_Wang2024_tomate | 1 | 1 | 0 | 0 |
| P12_Zhou2025_arroz | 31 | 0 | 0 | 31 |
| P6_Lauressergues2015_Medicago | 7 | 4 | 0 | 3 |
| P7_Chen2020_videira | 4 | 2 | 0 | 2 |

## P10_Guo2024_alamo

ORFs: 1 | ok: 1 | aviso: 0 | erro: 0 | tabelas com ORFs: 0/0 | captação: claude-code / respostas.json

miPEPs: 1 (miPEP166i) | ok: 1 | aviso: 0 | erro: 0. Detalhes em P10_Guo2024_alamo_mipeps.xlsx.
Conferente: 10 decisões da IA revisadas; concordância 100% (10 confirmadas, 0 discordâncias, 0 incertas). Detalhes em conferencia.csv.
**Avisos da extração:**
- Nomes de miPEP citados no texto e fora da lista (confira se são deste trabalho): miPEP164c, miPEP165a, miPEP166, miPEP172c, miPEP858a


## P11_Wang2024_tomate

ORFs: 1 | ok: 1 | aviso: 0 | erro: 0 | tabelas com ORFs: 0/0 | captação: claude-code / respostas.json

miPEPs: 1 (miPEP396a) | ok: 1 | aviso: 0 | erro: 0. Detalhes em P11_Wang2024_tomate_mipeps.xlsx.
Conferente: 9 decisões da IA revisadas; concordância 100% (9 confirmadas, 0 discordâncias, 0 incertas). Detalhes em conferencia.csv.
**Avisos da extração:**
- Nomes de miPEP citados no texto e fora da lista (confira se são deste trabalho): miPEP156a, miPEP156e, miPEP165a, miPEP171b, miPEP172c, miPEP396, miPEP408, miPEP858a


## P12_Zhou2025_arroz

ORFs: 31 | ok: 0 | aviso: 0 | erro: 31 | tabelas com ORFs: 1/8 | captação: claude-code / respostas.json

miPEPs: 10 (OsmiPEP162a, OsmiPEP156j, OsmiPEP168a, OsmiPEP159a, OsmiPEP160e, OsmiPEP166c, OsmiPEP169j, OsmiPEP319b, OsmiPEP393b, OsmiPEP528) | ok: 0 | aviso: 10 | erro: 0. Detalhes em P12_Zhou2025_arroz_mipeps.xlsx.
Conferente: 30 decisões da IA revisadas; concordância 97% (29 confirmadas, 1 discordâncias, 0 incertas). Detalhes em conferencia.csv.
**Alertas do artigo:**
- [aviso] conferente_discorda: campo do artigo paper_citation = 'Plant Cell Reports (2025) 44:9'
**Flags mais comuns nas ORFs:** sem_identificacao (31), acima_de_small_orf (6)
**Avisos da extração:**
- Nomes de miPEP citados no texto e fora da lista (confira se são deste trabalho): miPEP162, miPEP162a, miPEP164b, miPEP171, miPEP171b, miPEP172b, miPEP172c, miPEP3635b, miPEP397a, miPEP408, miPEP858a


## P13_Yue2025_pLM4PEP

ORFs: 0 | ok: 0 | aviso: 0 | erro: 0 | tabelas com ORFs: 0/0 | captação: claude-code / respostas.json

Conferente: 2 decisões da IA revisadas; concordância 100% (2 confirmadas, 0 discordâncias, 0 incertas). Detalhes em conferencia.csv.
**Alertas do artigo:**
- [aviso] sem_versao_genoma: Versão do genoma não encontrada; coordenadas ficam ambíguas


## P6_Lauressergues2015_Medicago

ORFs: 7 | ok: 4 | aviso: 0 | erro: 3 | tabelas com ORFs: 0/0 | captação: claude-code / respostas.json

miPEPs: 7 (miPEP171b, miPEP165a, miPEP160b, miPEP164a, miPEP319a, miPEP169d, miPEP171e) | ok: 0 | aviso: 7 | erro: 0. Detalhes em P6_Lauressergues2015_Medicago_mipeps.xlsx.
Conferente: 17 decisões da IA revisadas; concordância 100% (17 confirmadas, 0 discordâncias, 0 incertas). Detalhes em conferencia.csv.
**Alertas do artigo:**
- [aviso] sem_versao_genoma: Versão do genoma não encontrada; coordenadas ficam ambíguas
**Flags mais comuns nas ORFs:** sem_identificacao (3)
**Avisos da extração:**
- Nomes de miPEP citados no texto e fora da lista (confira se são deste trabalho): miPEP65a


## P7_Chen2020_videira

ORFs: 4 | ok: 2 | aviso: 0 | erro: 2 | tabelas com ORFs: 0/0 | captação: claude-code / respostas.json

miPEPs: 4 (vvi-miPEP171d1, vvi-miPEP171d2, vvi-miPEP171d3, ath-miPEP171c) | ok: 1 | aviso: 3 | erro: 0. Detalhes em P7_Chen2020_videira_mipeps.xlsx.
Conferente: 10 decisões da IA revisadas; concordância 90% (9 confirmadas, 1 discordâncias, 0 incertas). Detalhes em conferencia.csv.
**Alertas do artigo:**
- [aviso] sem_versao_genoma: Versão do genoma não encontrada; coordenadas ficam ambíguas
- [aviso] conferente_discorda: campo do artigo tissue_or_cell = 'grape tissue culture plantlets'
**Flags mais comuns nas ORFs:** sem_identificacao (2)
**Avisos da extração:**
- Nomes de miPEP citados no texto e fora da lista (confira se são deste trabalho): miPEP165a, miPEP171b, miPEP171c, miPEP171d, miPEP172c


## P8_Araujo2022_Fabaceae

ORFs: 0 | ok: 0 | aviso: 0 | erro: 0 | tabelas com ORFs: 0/0 | captação: claude-code / respostas.json

Conferente: 5 decisões da IA revisadas; concordância 60% (3 confirmadas, 0 discordâncias, 2 incertas). Detalhes em conferencia.csv.


## P9_Li2024_miPEPPred

ORFs: 0 | ok: 0 | aviso: 0 | erro: 0 | tabelas com ORFs: 0/0 | captação: claude-code / respostas.json

Conferente: 2 decisões da IA revisadas; concordância 100% (2 confirmadas, 0 discordâncias, 0 incertas). Detalhes em conferencia.csv.
**Alertas do artigo:**
- [aviso] sem_versao_genoma: Versão do genoma não encontrada; coordenadas ficam ambíguas


