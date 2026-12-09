"""Leitura da pasta de um artigo: PDF principal, material suplementar e meta.yaml.

Estrutura esperada (veja articles/README.md):

    articles/P5/
        meta.yaml              # artigo, DOI, espécie... (opcional, mas recomendado)
        paper.pdf              # ou qualquer .pdf na raiz; .txt/.md também servem
        supplementary/         # xlsx, xls, csv, tsv, txt, pdf, docx
"""

from __future__ import annotations

import re

import shutil
import subprocess
from dataclasses import dataclass, field
from pathlib import Path

import pandas as pd
import yaml

TABLE_EXT = {".xlsx", ".xlsm", ".xls", ".csv", ".tsv", ".tab"}
TEXT_EXT = {".txt", ".md"}
DOC_EXT = {".pdf", ".docx"}


@dataclass
class Table:
    name: str            # "arquivo.xlsx::Planilha1"
    raw: pd.DataFrame    # lida sem cabeçalho (header=None), tudo como texto


@dataclass
class Article:
    artigo: str
    folder: Path
    meta: dict
    pages: list[str]                       # texto do artigo, uma string por página
    supp_text: dict[str, str] = field(default_factory=dict)
    tables: list[Table] = field(default_factory=list)
    main_file: str = ""
    skipped: list[str] = field(default_factory=list)  # arquivos sem texto (imagens)
    notes: list[str] = field(default_factory=list)    # avisos da leitura (ex.: páginas lidas por OCR)
    figures: dict[str, str] = field(default_factory=dict)  # figuras extraídas: arquivo -> onde está

    @property
    def full_text(self) -> str:
        return "\n\n".join(f"[página {i + 1}]\n{p}" for i, p in enumerate(self.pages))


def pdf_pages(path: Path) -> list[str]:
    """Texto do PDF por página. Usa pdftotext (poppler) se existir, senão pdfplumber."""
    if shutil.which("pdftotext"):
        out = subprocess.run(
            # sem -layout: em PDFs de duas colunas o -layout intercala as colunas
            # linha a linha e quebra as frases (os trechos citados não eram achados)
            ["pdftotext", "-enc", "UTF-8", str(path), "-"],
            capture_output=True, text=True, timeout=300,
        )
        if out.returncode == 0 and out.stdout.strip():
            pages = out.stdout.split("\f")
            while pages and not pages[-1].strip():
                pages.pop()
            return pages
    # Sem pdftotext (comum no Windows): pypdf segue a ordem de leitura e respeita
    # as duas colunas; o pdfplumber fica só como último recurso.
    try:
        import pypdf

        return [(pg.extract_text() or "") for pg in pypdf.PdfReader(str(path)).pages]
    except Exception:
        import pdfplumber

        with pdfplumber.open(path) as pdf:
            return [(pg.extract_text() or "") for pg in pdf.pages]


UNIT_RE = r"(\d[\d.,]*)(\s*)m(M|L|g|l|mol|m)\b"


def _micro_sequences(path: Path) -> dict[int, list[tuple[str, bool]]]:
    """Por página, a sequência de (número+unidade, é_micro) lida com a fonte de cada trecho.

    Muitas revistas escrevem o μ com uma fonte de símbolos que os extratores de texto
    entregam como "m": "0,1 μM" vira "0,1 mM" (mil vezes mais). O sinal é um "m" sozinho,
    numa fonte diferente da do número logo antes. Essa leitura (pypdf) serve só para
    decidir quais "m" do texto do pdftotext são, na verdade, μ."""
    try:
        import pypdf
    except Exception:
        return {}
    out: dict[int, list[tuple[str, bool]]] = {}
    try:
        reader = pypdf.PdfReader(str(path))
    except Exception:
        return {}
    for i, page in enumerate(reader.pages):
        segs: list[tuple[str, str]] = []

        def visit(text, cm, tm, font, size, segs=segs):
            segs.append((text, str((font or {}).get("/BaseFont", ""))))

        try:
            page.extract_text(visitor_text=visit)
        except Exception:
            continue
        buf = []
        for j, (t, fn) in enumerate(segs):
            st = t.strip()
            k = j - 1
            while k >= 0 and not segs[k][0].strip():   # quebra de linha entre o número e o μ
                k -= 1
            if st == "m" and k >= 0 and fn != segs[k][1] and re.search(r"\d\s*$", segs[k][0]):
                buf.append(t.replace("m", "\u03bc"))
            else:
                buf.append(t)
        txt = "".join(buf)
        seq = [(m.group(1) + m.group(3), "\u03bc" in m.group(0))
               for m in re.finditer(r"(\d[\d.,]*)\s*([m\u03bc])(M|L|g|l|mol|m)\b", txt)]
        if any(x[1] for x in seq):
            out[i] = seq
    return out


def fix_micro(path: Path, pages: list[str], notes: list[str] | None = None) -> list[str]:
    """Troca "m" por "μ" nas unidades (mM, mL, mg...) que o PDF escreveu com μ."""
    seqs = _micro_sequences(path)
    fixed = 0
    for i, seq in seqs.items():
        if i >= len(pages):
            continue
        # a ordem das colunas muda entre os extratores: alinha por número+unidade,
        # na ordem em que cada um aparece
        queues: dict[str, list[bool]] = {}
        for key, micro in seq:
            queues.setdefault(key, []).append(micro)

        def repl(m, queues=queues):
            nonlocal fixed
            q = queues.get(m.group(1) + m.group(3))
            if q and q.pop(0):
                fixed += 1
                return f"{m.group(1)}{m.group(2)}\u03bc{m.group(3)}"
            return m.group(0)

        pages[i] = re.sub(UNIT_RE, repl, pages[i])
    if fixed and notes is not None:
        notes.append(f"{path.name}: {fixed} unidade(s) com μ que a conversão do PDF tinha trocado por m (ex.: μM)")
    return pages


def fill_scanned_pages(path: Path, pages: list[str], notes: list[str] | None = None,
                       min_chars: int = 40) -> list[str]:
    """Páginas sem camada de texto (PDF escaneado, página que é só uma imagem) são lidas
    por OCR. O texto do OCR passa a valer como texto do artigo para conferir as respostas."""
    from .figuras import has_ocr, ocr_pdf_page

    empty = [i for i, t in enumerate(pages) if len((t or "").strip()) < min_chars]
    if not empty:
        return pages
    if not has_ocr():
        if notes is not None:
            notes.append(f"{path.name}: {len(empty)} página(s) sem texto e sem OCR instalado (tesseract)")
        return pages
    done = []
    for i in empty:
        txt = ocr_pdf_page(path, i + 1)
        if len(txt.strip()) >= min_chars:
            pages[i] = txt
            done.append(str(i + 1))
    if done and notes is not None:
        notes.append(f"{path.name}: página(s) {', '.join(done)} sem texto, lidas por OCR (confira os valores)")
    return pages


def docx_text(path: Path) -> str:
    import docx

    d = docx.Document(str(path))
    parts = [p.text for p in d.paragraphs]
    for t in d.tables:
        for r in t.rows:
            parts.append("\t".join(c.text for c in r.cells))
    return "\n".join(parts)


def read_tables(path: Path) -> list[Table]:
    ext = path.suffix.lower()
    tables: list[Table] = []
    if ext in {".xlsx", ".xlsm", ".xls"}:
        sheets = pd.read_excel(path, sheet_name=None, header=None, dtype=str)
        for sheet, df in sheets.items():
            df = df.dropna(how="all").dropna(axis=1, how="all")
            if not df.empty:
                tables.append(Table(f"{path.name}::{sheet}", df.reset_index(drop=True)))
    else:
        sep = "," if ext == ".csv" else "\t"
        df = pd.read_csv(path, sep=sep, header=None, dtype=str, engine="python",
                         on_bad_lines="skip", comment=None)
        df = df.dropna(how="all").dropna(axis=1, how="all")
        if not df.empty:
            tables.append(Table(path.name, df.reset_index(drop=True)))
    return tables


SKIP_NAMES = {"meta.yaml", "meta.yml", "readme.md", "fontes.md", ".gitkeep"}


_SUPP_NAME = re.compile(r"supp|suppl|^mmc\d|[-_]s\d{3}$|^table[ _]?s\d|data[ _]?set", re.I)


def _main_document(folder: Path) -> Path | None:
    """O artigo principal: paper.pdf se existir; senão o MAIOR PDF da pasta
    (a tabela suplementar em .docx ou um PDF pequeno de suplementar não podem
    ser confundidos com o artigo); só então .docx/.md/.txt."""
    for name in ("paper.pdf", "paper.md", "paper.txt"):
        if (folder / name).exists():
            return folder / name
    files = [p for p in folder.iterdir() if p.is_file() and p.name.lower() not in SKIP_NAMES]
    pdfs = [p for p in files if p.suffix.lower() == ".pdf"]
    if pdfs:
        # Um PDF com nome de suplementar (supplementary, _supp, mmc1, -s001) só vira o
        # principal se não houver outro: o suplementar pode ser maior que o artigo.
        main = [p for p in pdfs if not _SUPP_NAME.search(p.stem)] or pdfs
        return max(main, key=lambda p: p.stat().st_size)
    others = [p for p in files if p.suffix.lower() in {".docx"} | TEXT_EXT]
    if others:
        return max(others, key=lambda p: p.stat().st_size)
    # artigo só em imagens (fotos ou escaneado em jpg/png/tif): lido por OCR
    from .figuras import IMG_EXT
    imgs = sorted(p for p in files if p.suffix.lower() in IMG_EXT)
    return imgs[0] if imgs else None


def _read_supplementary(art: "Article", p: Path) -> None:
    ext = p.suffix.lower()
    try:
        if ext in TABLE_EXT:
            art.tables.extend(read_tables(p))
        elif ext == ".pdf":
            art.supp_text[p.name] = "\n".join(fill_scanned_pages(p, fix_micro(p, pdf_pages(p), art.notes), art.notes))
        elif ext == ".docx":
            art.supp_text[p.name] = docx_text(p)
        elif ext in TEXT_EXT:
            art.supp_text[p.name] = p.read_text(encoding="utf-8", errors="replace")
        else:
            # imagens: viram figuras (trabalho/<artigo>/figuras) e o OCR fica em figuras.json
            art.skipped.append(p.name)
    except Exception as exc:  # um arquivo ruim não derruba o artigo
        art.supp_text[f"{p.name} (ERRO)"] = f"Falha ao ler: {exc}"


def load_article(folder: Path) -> Article:
    folder = Path(folder)
    meta_path = folder / "meta.yaml"
    meta = yaml.safe_load(meta_path.read_text(encoding="utf-8")) if meta_path.exists() else {}
    meta = meta or {}
    artigo = str(meta.get("artigo") or folder.name)

    main = _main_document(folder)
    if main is None:
        raise FileNotFoundError(f"Nenhum PDF/texto principal em {folder}")
    from .figuras import IMG_EXT, has_ocr, ocr_image

    notes: list[str] = []
    if main.suffix.lower() == ".pdf":
        pages = fill_scanned_pages(main, fix_micro(main, pdf_pages(main), notes), notes)
    elif main.suffix.lower() == ".docx":
        pages = [docx_text(main)]
    elif main.suffix.lower() in IMG_EXT:
        # artigo só em imagens: cada imagem vira uma página, lida por OCR
        imgs = sorted(p for p in folder.iterdir() if p.is_file() and p.suffix.lower() in IMG_EXT)
        pages = [ocr_image(p) for p in imgs]
        notes.append(("artigo só em imagens, lido por OCR: " + ", ".join(p.name for p in imgs))
                     if has_ocr() else "artigo só em imagens e sem OCR instalado (tesseract)")
    else:
        pages = main.read_text(encoding="utf-8", errors="replace").split("\f")

    art = Article(artigo=artigo, folder=folder, meta=meta, pages=pages, main_file=main.name, notes=notes)

    # Material suplementar: a pasta supplementary/ E qualquer outro arquivo
    # solto na pasta do artigo (planilhas, docx, PDFs menores).
    # Notas .md do pesquisador (ex.: conferência de contagens) não são material do
    # artigo: entrariam no texto e deixariam passar respostas que não estão no PDF.
    supp_files = [p for p in sorted(folder.iterdir())
                  if p.is_file() and p != main and p.name.lower() not in SKIP_NAMES
                  and p.suffix.lower() != ".md"]
    supp = folder / "supplementary"
    if supp.is_dir():
        supp_files += [p for p in sorted(supp.rglob("*"))
                       if p.is_file() and p.name.lower() not in SKIP_NAMES]
    for p in supp_files:
        _read_supplementary(art, p)
    return art


def list_articles(root: Path) -> list[Path]:
    root = Path(root)
    # Pastas ainda sem o artigo (só meta.yaml e FONTES.md) ficam de fora até o PDF chegar.
    return sorted(p for p in root.iterdir()
                  if p.is_dir() and not p.name.startswith(("_", "."))
                  and _main_document(p) is not None)
