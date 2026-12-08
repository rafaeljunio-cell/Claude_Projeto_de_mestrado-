# Artigos de teste

Uma pasta por artigo (P6, P7 e P10 a P27), todos sobre miPEPs (peptídeos codificados por pri-miRNAs).
Cada pasta tem o PDF (`paper.pdf`), um `meta.yaml` com o DOI (e a espécie, quando o artigo
estuda uma só) e um `FONTES.md` com a referência, a licença e os links do material
suplementar. Planilhas, docx e PDFs soltos na pasta entram como material suplementar;
arquivos `.md` e subpastas (exceto `supplementary/`) são ignorados pela extração.

O `pipeline/config.yaml` já aponta para esta pasta. Os resultados vão para `_resultados/`,
e os miPEPs detalhados para `_resultados/mipeps.xlsx`.

As pastas P14 a P27 ainda não têm o PDF: só `meta.yaml` e `FONTES.md`. Os campos
marcados "a confirmar" no `FONTES.md` serão conferidos quando o PDF chegar.
