"""Figuras e imagens dos artigos (sem IA).

Muitos dados de miPEPs só aparecem em figuras: sequências em alinhamentos, tabelas
coladas como imagem, PDFs escaneados. Este módulo:

1. extrai as figuras de cada PDF (principal e suplementares) e copia as imagens soltas
   da pasta do artigo (png, jpg, tif...) para trabalho/<artigo>/figuras/;
2. guarda a legenda (copiada do texto da mesma página) e o OCR de cada figura em
   figuras.json, para quem responde saber onde procurar;
3. faz OCR das páginas sem camada de texto (PDF escaneado) e de artigos que são só imagens.

Uma resposta tirada de figura não pode ser conferida no texto do PDF. Por isso ela é
aceita só se apontar uma figura que existe, e o `montar` exige uma segunda leitura
independente da mesma figura pelo conferente (dupla transcrição): se as duas leituras
não forem iguais, o miPEP fica com status de erro.
"""

from __future__ import annotations

import hashlib
import json
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

IMG_EXT = {".png", ".jpg", ".jpeg", ".tif", ".tiff", ".gif", ".bmp", ".webp"}
CAPTION_RE = re.compile(r"^\s*((?:Supplementary\s+)?(?:Fig(?:ure)?\.?|Table)\s*S?\d+[A-Za-z]?)\b", re.I | re.M)
MIN_SIDE = 150          # imagens menores são logotipos, ícones e símbolos
MAX_FIGURES = 80        # por artigo


def has_ocr() -> bool:
    return shutil.which("tesseract") is not None


def ocr_image(path: Path, timeout: int = 120) -> str:
    """OCR com tesseract; imagens pequenas são ampliadas antes (letras de alinhamento)."""
    if not has_ocr():
        return ""
    src = Path(path)
    try:
        from PIL import Image

        with Image.open(src) as im:
            im = im.convert("RGB")
            if max(im.size) < 2000:
                f = max(2, int(2000 / max(im.size)))
                im = im.resize((im.width * f, im.height * f), Image.LANCZOS)
            tmp = Path(tempfile.mkdtemp()) / "ocr.png"
            im.save(tmp)
            src = tmp
    except Exception:
        pass
    try:
        out = subprocess.run(["tesseract", str(src), "-", "--psm", "3"], capture_output=True,
                             text=True, timeout=timeout)
        return out.stdout.strip() if out.returncode == 0 else ""
    except Exception:
        return ""


def ocr_pdf_page(pdf: Path, page: int, dpi: int = 300) -> str:
    """OCR de uma página do PDF (para páginas escaneadas, sem camada de texto)."""
    if not has_ocr():
        return ""
    with tempfile.TemporaryDirectory() as d:
        _render_pages(Path(pdf), [page], Path(d), dpi=dpi)
        imgs = sorted(Path(d).glob("pagina-*.png"))
        return ocr_image(imgs[0]) if imgs else ""


def _caption(page_text: str) -> str:
    """Legendas de figuras/tabelas da página, copiadas do texto (até 600 caracteres cada)."""
    caps = []
    for m in CAPTION_RE.finditer(page_text or ""):
        caps.append(re.sub(r"\s+", " ", page_text[m.start():m.start() + 600]).strip())
    return " || ".join(caps)


def _near_caption(pages_text: list[str], page: int) -> str:
    """Legenda da página da figura; se não houver, a da página seguinte (a legenda às
    vezes fica na página de baixo)."""
    for pg in (page, page + 1):
        if 1 <= pg <= len(pages_text):
            c = _caption(pages_text[pg - 1])
            if c:
                return c if pg == page else f"(página {pg}) {c}"
    return ""


def _slug(name: str) -> str:
    return re.sub(r"[^A-Za-z0-9]+", "_", Path(name).stem).strip("_")[:40] or "arquivo"


def _embedded_images(pdf: Path, d: Path) -> None:
    """Imagens embutidas como im-<página>-<n>.png: pdfimages (poppler) ou, sem ele, pypdf."""
    if shutil.which("pdfimages"):
        subprocess.run(["pdfimages", "-png", "-p", str(pdf), str(d / "im")], capture_output=True, timeout=600)
        return
    try:
        import pypdf

        n = 0
        for pg, page in enumerate(pypdf.PdfReader(str(pdf)).pages, 1):
            for img in page.images:
                try:
                    img.image.convert("RGB").save(d / f"im-{pg:03d}-{n:03d}.png")
                    n += 1
                except Exception:
                    continue
    except Exception:
        pass


def _render_pages(pdf: Path, pages: list[int], d: Path, dpi: int = 200) -> None:
    """Páginas inteiras como pagina-<página>.png: pdftoppm (poppler) ou, sem ele, pypdfium2."""
    if not pages:
        return
    if shutil.which("pdftoppm"):
        for pg in pages:
            subprocess.run(["pdftoppm", "-f", str(pg), "-l", str(pg), "-r", str(dpi), "-png",
                            str(pdf), str(d / f"pagina-{pg:03d}")], capture_output=True, timeout=300)
        return
    try:
        import pypdfium2 as pdfium

        doc = pdfium.PdfDocument(str(pdf))
        for pg in pages:
            if 1 <= pg <= len(doc):
                doc[pg - 1].render(scale=dpi / 72).to_pil().save(d / f"pagina-{pg:03d}.png")
    except Exception:
        pass


def _pdf_figures(pdf: Path, pages_text: list[str], outdir: Path, seen: set[str]) -> list[dict]:
    """Imagens embutidas (pdfimages) e, nas páginas com legenda de figura, a página
    inteira renderizada (pega figuras vetoriais, que não têm imagem embutida)."""
    out: list[dict] = []
    prefix = _slug(pdf.name)
    with tempfile.TemporaryDirectory() as d:
        caption_pages = {i for i, t in enumerate(pages_text, 1) if CAPTION_RE.search(t or "")}
        _embedded_images(pdf, Path(d))
        _render_pages(pdf, sorted(caption_pages), Path(d))
        from PIL import Image

        for f in sorted(Path(d).glob("*.png")):
            m = re.match(r"im-(\d+)-(\d+)", f.stem) or re.match(r"pagina-(\d+)", f.stem)
            if not m:
                continue
            page = int(m.group(1))
            try:
                with Image.open(f) as im:
                    w, h = im.size
            except Exception:
                continue
            if min(w, h) < MIN_SIDE:
                continue
            digest = hashlib.sha1(f.read_bytes()).hexdigest()
            if digest in seen:
                continue
            seen.add(digest)
            kind = "pagina" if f.stem.startswith("pagina") else f"img{m.group(2)}"
            name = f"{prefix}_p{page}_{kind}.png"
            shutil.copy(f, outdir / name)
            out.append({"arquivo": name, "origem": pdf.name, "pagina": page,
                        "tipo": "página inteira" if kind == "pagina" else "imagem embutida",
                        "tamanho_px": f"{w}x{h}",
                        "legenda": _near_caption(pages_text, page)})
    return out


def extract_figures(art, outdir: Path, with_ocr: bool = True) -> list[dict]:
    """Extrai as figuras do artigo para outdir e devolve a lista (também gravada em figuras.json)."""
    from .ingest import pdf_pages

    outdir = Path(outdir)
    if outdir.exists():
        shutil.rmtree(outdir)
    outdir.mkdir(parents=True)
    seen: set[str] = set()
    figs: list[dict] = []
    folder = Path(art.folder)
    files = [p for p in sorted(folder.rglob("*")) if p.is_file() and not p.name.startswith(".")]
    main = folder / art.main_file
    pdfs = [main] if main.suffix.lower() == ".pdf" else []
    pdfs += [p for p in files if p.suffix.lower() == ".pdf" and p != main]
    for pdf in pdfs:
        texts = art.pages if pdf == main else pdf_pages(pdf)
        try:
            figs += _pdf_figures(pdf, texts, outdir, seen)
        except Exception as exc:
            figs.append({"arquivo": "", "origem": pdf.name, "erro": f"falha ao extrair figuras: {exc}"})
    for p in files:
        if p.suffix.lower() not in IMG_EXT:
            continue
        name = f"{_slug(p.name)}.png"
        try:
            from PIL import Image

            with Image.open(p) as im:
                im.convert("RGB").save(outdir / name)
                w, h = im.size
        except Exception:
            continue
        figs.append({"arquivo": name, "origem": p.name, "pagina": None, "tipo": "arquivo de imagem",
                     "tamanho_px": f"{w}x{h}", "legenda": ""})
    figs = [f for f in figs if f.get("arquivo")][:MAX_FIGURES]
    if with_ocr:
        for f in figs:
            f["ocr"] = ocr_image(outdir / f["arquivo"])[:3000]
    (outdir.parent / "figuras.json").write_text(json.dumps(figs, ensure_ascii=False, indent=1), encoding="utf-8")
    return figs


def load(work_dir: Path, artigo: str) -> dict[str, str]:
    """{arquivo da figura: onde ela está}, a partir de trabalho/<artigo>/figuras.json."""
    f = Path(work_dir) / artigo / "figuras.json"
    if not f.exists():
        return {}
    out = {}
    for fig in json.loads(f.read_text(encoding="utf-8")):
        where = fig.get("origem", "")
        if fig.get("pagina"):
            where += f", página {fig['pagina']}"
        out[fig["arquivo"]] = where
    return out


FIG_TAG = re.compile(r"^\[figura: ([^\]|]+)(?:\|([^\]]*))?\]\s*")


def tag(figura: str, where: str, trecho: str | None) -> str:
    """Marca o trecho de uma resposta lida de figura: '[figura: arquivo|origem, página] legenda'."""
    return f"[figura: {figura}|{where}] {trecho or ''}".strip()


def parse_tag(trecho: str | None) -> tuple[str | None, str | None, str | None]:
    """Devolve (arquivo, onde, resto do trecho) se o trecho veio de figura."""
    if not trecho:
        return None, None, trecho
    m = FIG_TAG.match(trecho)
    if not m:
        return None, None, trecho
    return m.group(1).strip(), (m.group(2) or "").strip(), trecho[m.end():] or None
