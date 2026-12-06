# Relatório da extração

Última execução: `claude-code / respostas.json`, 812 perguntas/chamadas (tokens de entrada: 0, saída: 0)

| artigo | ORFs | ok | aviso | erro |
|---|---|---|---|---|
| P10_Guo2024_alamo | 1 | 1 | 0 | 0 |
| P11_Wang2024_tomate | 1 | 1 | 0 | 0 |
| P12_Zhou2025_arroz | 31 | 0 | 0 | 31 |
| P14_PescadorDionisio2026_tomate | 107 | 75 | 27 | 5 |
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


## P14_PescadorDionisio2026_tomate

ORFs: 107 | ok: 75 | aviso: 27 | erro: 5 | tabelas com ORFs: 1/58 | captação: claude-code / respostas.json

miPEPs: 106 (sly-MIPEP10528, sly-MIPEP10529, sly-MIPEP10530, sly-MIPEP10531, sly-MIPEP10532, sly-MIPEP10533, sly-MIPEP10534, sly-MIPEP10535a, sly-MIPEP10535b, sly-MIPEP10536, sly-MIPEP10537, sly-MIPEP10538, sly-MIPEP10539, sly-MIPEP10540, sly-MIPEP10541, sly-MIPEP10542, sly-MIPEP156a, sly-MIPEP156b, sly-MIPEP156d, sly-MIPEP156e, sly-MIPEP159, sly-MIPEP159b, sly-MIPEP160a, sly-MIPEP162, sly-MIPEP164b, sly-MIPEP166, sly-MIPEP166a, sly-MIPEP166b, sly-MIPEP166c, sly-MIPEP167a, sly-MIPEP167b, sly-MIPEP168a, sly-MIPEP168b, sly-MIPEP169a, sly-MIPEP169b, sly-MIPEP169c, sly-MIPEP169d, sly-MIPEP169e, sly-MIPEP169f, sly-MIPEP171a, sly-MIPEP171b, sly-MIPEP171c, sly-MIPEP171d, sly-MIPEP171e, sly-MIPEP171f, sly-MIPEP172a, sly-MIPEP172b, sly-MIPEP172c, sly-MIPEP172d, sly-MIPEP1916, sly-MIPEP1917, sly-MIPEP1918, sly-MIPEP1919a, sly-MIPEP1919b, sly-MIPEP1919c, sly-MIPEP319a, sly-MIPEP319b, sly-MIPEP319c, sly-MIPEP319d, sly-MIPEP390a, sly-MIPEP390b, sly-MIPEP391, sly-MIPEP393, sly-MIPEP394, sly-MIPEP395a, sly-MIPEP395b, sly-MIPEP396a, sly-MIPEP396b, sly-MIPEP397, sly-MIPEP398a, sly-MIPEP399, sly-MIPEP399b, sly-MIPEP403, sly-MIPEP408, sly-MIPEP477, sly-MIPEP482, sly-MIPEP482a, sly-MIPEP482b, sly-MIPEP482c, sly-MIPEP482d, sly-MIPEP530, sly-MIPEP5302a, sly-MIPEP5303, sly-MIPEP6022, sly-MIPEP6023, sly-MIPEP6024, sly-MIPEP6025, sly-MIPEP6026, sly-MIPEP6027, sly-MIPEP7981a, sly-MIPEP7981b, sly-MIPEP7981c, sly-MIPEP7981d, sly-MIPEP7981e, sly-MIPEP7981f, sly-MIPEP827, sly-MIPEP9469, sly-MIPEP9470, sly-MIPEP9472, sly-MIPEP9473, sly-MIPEP9474, sly-MIPEP9475, sly-MIPEP9476, sly-MIPEP9477, sly-MIPEP9478, sly-MIPEP9479) | ok: 101 | aviso: 0 | erro: 5. Detalhes em P14_PescadorDionisio2026_tomate_mipeps.xlsx.
Conferente: 12 decisões da IA revisadas; concordância 92% (11 confirmadas, 1 discordâncias, 0 incertas). Detalhes em conferencia.csv.
**Alertas do artigo:**
- [aviso] conferente_discorda: campo do artigo original_evidence = 'strand-specific (stranded) library'
**Flags mais comuns nas ORFs:** nt_nao_multiplo_de_3 (28), nt_sem_stop (28), traducao_diverge (5)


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


