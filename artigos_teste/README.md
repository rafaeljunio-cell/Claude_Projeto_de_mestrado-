# Artigos de teste

Uma pasta por artigo (P6 a P14), todos sobre miPEPs (peptídeos codificados por pri-miRNAs).
Cada pasta tem o PDF (`paper.pdf`), um `meta.yaml` com o DOI (e a espécie, quando o artigo
estuda uma só) e um `FONTES.md` com a referência, a licença e os links do material
suplementar. Planilhas, docx e PDFs soltos na pasta entram como material suplementar;
arquivos `.md` e subpastas (exceto `supplementary/`) são ignorados pela extração.

O `pipeline/config.yaml` já aponta para esta pasta. Os resultados vão para `_resultados/`,
e os miPEPs detalhados para `_resultados/mipeps.xlsx`.
