# Conferência das contagens de sORFs (P5)

Data: 2026-11-29. Artigo: An et al. 2023, *J Agric Food Chem* 71(44):16657–16668, DOI 10.1021/acs.jafc.3c03922.
Arquivos lidos: `acs.jafc.3c03922.pdf` (artigo, 12 p.), `jf3c03922_si_001.pdf` (Figs. S1–S17) e `jf3c03922_si_002.xlsx` (Tabs. S1–S8).
Páginas = página do PDF (p.1 = primeira página do arquivo).

## Resumo

| Artigo | Texto do PDF | Linhas na tabela-fonte | Linhas ≤100 aa traduzidas (IDs) | search_results | Bate? |
|---|---|---|---|---|---|
| P5 Medicago (An 2023) | 20.175 uORF + 14.074 dORF + 18.040 lncORF = 52.289 candidatos; traduzidos no CK: 16.026 + 11.343 + 17.206 | 20.175 + 14.074 + 18.040 = 52.289 | 17.888 + 12.540 + 17.225 = 47.653 | **46.602** | Bate (candidatos e traduzidos no CK batem exatamente com a tabela) |

## Texto

- `[T] | p.7 | "20 175 uORFs (in the 5′ UTRs), and 14 074 dORFs (in the 3′ UTRs) were found in this study (Figure 5A, Tables S6 and S7)."`
- `[T] | p.7 | "18 040 lncORFs (open reading frames located in lncRNA regions) were identified"`
- `[T] | p.3 | "The FPKM value (≥1) was used to identify translated small ORFs."`
- `[T] | p.8 | "a total of 16 026 (uORFs), 11 343 (dORFs), and 17 206 (lncORFs) translated sORFs were identified in the CK group (Figure 5D)."`
- `[T] | p.7 | "77, 71, and 72% had non-ATG start codons in uORFs, dORFs, and lncORFs, respectively"`
- `[T] | p.3 | "ORF lengths of 60−450 nt were extracted to obtain small ORFs."` (= 20 a 150 aa, por isso há ORFs >100 aa)

## Tabelas (si_002.xlsx, cabeçalho na linha 2)

| Aba | Linhas | CK-FPKM ≥1 | Salt-FPKM ≥1 | CK ou Salt ≥1 | não-ATG | >100 aa |
|---|---|---|---|---|---|---|
| Table S6 uORF | 20.175 | **16.026** ✓ | 14.401 | 18.378 | 77,2 % ✓ | 609 |
| Table S7 dORF | 14.074 | **11.343** ✓ | 11.142 | 13.059 | 70,7 % ✓ | 614 |
| Table S8 lncORF | 18.040 | **17.206** ✓ | 17.146 | 18.040 | 72,3 % ✓ | 815 |

As Tabelas S6–S8 trazem **todos os candidatos do RiboCode**, traduzidos e não traduzidos. O critério de tradução (FPKM ≥1) foi aplicado por nós com as colunas de FPKM.

## search_results

46.602 linhas = 17.888 uORF + 12.540 dORF + 16.174 lncORF, com 47.653 IDs originais.
Por condição (FPKM ≥1): CK e Salt 35.297; só CK 6.571; só Salt 4.734.

## Diferenças

1. 52.289 − 2.038 (>100 aa, `P5_fora_do_escopo_gt100aa.csv`) = 50.251 IDs ≤100 aa.
2. 50.251 − 2.598 não traduzidos (FPKM <1 em CK e Salt: 1.678 uORF + 920 dORF + 0 lncORF; `P5_nao_traduzidos_FPKM_lt1.csv`) = 47.653 IDs.
3. 47.653 − 1.051 = 46.602: 909 linhas de lncORF juntam 1.960 IDs (mesmo gene MSTRG.N + mesma sequência nt em isoformas diferentes). uORF/dORF não tiveram fusão.
4. Critério de condição: incluí ORFs com FPKM ≥1 em **CK ou Salt**. O texto só conta o CK. Se for só CK, ficam 15.600 uORF + 10.875 dORF + 16.411 lncORF IDs. `[?]` decisão de vocês.
5. Possíveis duplicatas entre classes (não fundidas): 458 uORFs e 357 dORFs têm sequência idêntica a um lncORF (815 pares, 203 pares transcrito × gene MSTRG). Sem coordenada genômica não dá para provar o mesmo locus. `P5_possiveis_duplicatas_lncORF_x_uORF_dORF.csv`. `[?]`
6. Os 282 nORFs e 47.897 mORFs do texto (p.7) não estão em S6–S8 e não entram (mORF = CDS anotado; nORF sem tabela).
7. ORFs aninhados (mesmo stop, inícios alternativos ATG/CTG/GTG/TTG) são comuns: mantidos como ORFs distintos, como na tabela.
