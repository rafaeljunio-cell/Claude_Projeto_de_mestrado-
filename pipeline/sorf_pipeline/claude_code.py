"""Ponte entre o pipeline e o Claude Code.

Nesta versão quem faz a captação é o Claude Code, no seu computador. O fluxo
tem três passos, e só o do meio usa IA:

1. `preparar`  (Python, sem IA) lê cada artigo da pasta do Google Drive e
   escreve em trabalho/<artigo>/ as perguntas do pipeline, exatamente as
   mesmas que um modelo local receberia: uma por campo do artigo, uma por
   coluna do banco em cada planilha, com o trecho do texto ou a prévia da
   tabela que interessa a cada uma.
2. `/extrair`  (Claude Code) responde às perguntas uma a uma, só copiando do
   texto ou escolhendo entre as opções, e grava trabalho/<artigo>/respostas.json.
   Um subagente conferente, com contexto limpo, revisa cada resposta e grava
   conferencia.json.
3. `montar`    (Python, sem IA) aplica as respostas: confere cada trecho no
   PDF (o que não estiver lá é descartado), copia as linhas das planilhas,
   padroniza, valida (Biopython, NCBI) e grava os resultados no Drive e no site.

Assim o Claude Code nunca escreve uma linha do banco diretamente: ele só
responde perguntas, e o código decide o que entra.
"""

from __future__ import annotations

import hashlib
import json
import time
from pathlib import Path

from . import mipep
from .consulta import Choice, LiteralList, Literal_
from .extract import extract_article
from .ingest import list_articles, load_article
from .llm import LLM

ORF_FIELD_QUESTIONS = [
    ("associated_mirna", "Qual pri-miRNA ou miRNA codifica o {nome}?"),
    ("original_evidence", "Como a tradução ou a atividade do {nome} foi comprovada (método)?"),
    ("functional_information", "Qual efeito ou função biológica o artigo atribui ao {nome}?"),
    ("tissue_or_cell", "Em qual tecido ou tipo de célula o {nome} foi estudado?"),
]

# Muda quando o conjunto de perguntas muda (ex.: perguntas de miPEP). Artigos já
# respondidos ganham só as perguntas novas; as respostas antigas são mantidas.
QUESTIONS_VERSION = 5  # 3: figuras; 4: μ corrigido; 5: genes-alvo afetados x testados

INSTRUCTIONS = (
    "Responda cada pergunta separadamente, na ordem. Não gere texto: "
    "para tipo 'literal', copie a resposta e a frase de onde ela saiu exatamente como estão no "
    "contexto (ou em texto.md), ou use null se não estiver escrito; para 'escolha', use uma das "
    "opções exatamente como listada; para 'lista', copie os nomes exatamente. Depois de responder "
    "a pergunta de nomes de ORFs, responda os 'modelos_orf' para cada nome encontrado. Depois da "
    "pergunta de nomes de miPEPs (mipeps:...:nomes), responda TODOS os 'modelos_mipep' para cada "
    "miPEP listado. Se respostas.json já existir, responda só os ids que ainda não estão nele. "
    "Procure cada informação no texto, nas legendas, no material suplementar (texto.md), nas planilhas e, "
    "se só existir numa figura (sequência em alinhamento, tabela em imagem, valor em gráfico com rótulo), "
    "abra a figura listada em 'figuras' (pasta figuras/) e responda {\"resposta\": valor lido, "
    "\"figura\": arquivo, \"trecho\": legenda copiada do texto}. Copie o que está na figura, sem "
    "interpretar nem completar; se a leitura não for nítida, use null."
)


def folder_hash(folder: Path) -> str:
    h = hashlib.sha256()
    for p in sorted(folder.rglob("*")):
        if p.is_file() and not p.name.startswith("."):
            st = p.stat()
            h.update(f"{p.relative_to(folder)}|{st.st_size}|{int(st.st_mtime)}".encode())
    return h.hexdigest()[:16]


def _kind(model_cls) -> str:
    return {Literal_: "literal", Choice: "escolha", LiteralList: "lista"}.get(model_cls, "outro")


def _split(user: str) -> tuple[str, str]:
    text = user.removeprefix("Pergunta: ")
    q, _, ctx = text.partition("\n\n")
    return q.strip(), ctx.strip()


class RecordingLLM(LLM):
    """Anota cada pergunta que o pipeline faria, sem responder nada."""

    provider = "gravador"

    def __init__(self):
        super().__init__(model="nenhum")
        self.questions: list[dict] = []

    def structured(self, task, system, user, model_cls, schema=None):
        q, ctx = _split(user)
        item = {"id": task, "tipo": _kind(model_cls), "pergunta": q, "contexto": ctx}
        if schema and "enum" in json.dumps(schema):
            item["opcoes"] = schema["properties"]["escolha"]["enum"]
        self.questions.append(item)
        if model_cls is Choice:  # "SIM" para que as perguntas de coluna também sejam anotadas
            return Choice(escolha="SIM" if task.endswith(":tem_orfs") else "NENHUMA")
        return model_cls()


def preparar(articles_dir: Path, work_dir: Path, only: set[str] | None = None, force: bool = False) -> list[dict]:
    """Escreve trabalho/<artigo>/{perguntas.json, texto.md}. Devolve um resumo por artigo."""
    work_dir.mkdir(parents=True, exist_ok=True)
    summary = []
    for folder in list_articles(articles_dir):
        if only and folder.name not in only:
            continue
        art = load_article(folder)
        dest = work_dir / art.artigo
        dest.mkdir(parents=True, exist_ok=True)
        h = folder_hash(folder)
        qfile = dest / "perguntas.json"
        answered = (dest / "respostas.json").exists()
        same_files = False
        if qfile.exists() and not force:
            try:
                old_q = json.loads(qfile.read_text(encoding="utf-8"))
                same_files = old_q.get("hash") == h
                if same_files and old_q.get("versao_perguntas", 1) == QUESTIONS_VERSION:
                    summary.append({"artigo": art.artigo, "estado": "respondido" if answered else "pendente",
                                    "perguntas": None})
                    continue
            except json.JSONDecodeError:
                pass
        from . import figuras
        figs = figuras.extract_figures(art, dest / "figuras")
        art.figures = figuras.load(work_dir, art.artigo)
        rec = RecordingLLM()
        extract_article(art, rec)
        data = {
            "artigo": art.artigo, "pasta": str(folder), "hash": h, "versao_perguntas": QUESTIONS_VERSION,
            "gerado_em": time.strftime("%Y-%m-%d %H:%M"),
            "arquivo_principal": art.main_file,
            "instrucoes": INSTRUCTIONS,
            "formato_respostas": {
                "literal": {"resposta": "texto copiado ou null", "trecho": "frase completa copiada ou null"},
                "escolha": {"escolha": "uma das opcoes"},
                "lista": {"respostas": ["nome copiado", "..."]},
            },
            "notas_leitura": art.notes,
            "figuras": [{k: (v[:800] if k == "ocr" and isinstance(v, str) else v) for k, v in f.items()}
                        for f in figs],
            "perguntas": rec.questions,
            "modelos_orf": [{"id": f"orf:{art.artigo}:<NOME>:{campo}", "tipo": "literal",
                             "pergunta": q.replace("{nome}", "<NOME>")} for campo, q in ORF_FIELD_QUESTIONS],
            "modelos_mipep": [{"id": mipep.task_id(art.artigo, "<NOME>", campo), "tipo": "literal",
                               "pergunta": mipep.question(campo, "<NOME>")} for campo in mipep.MIPEP_FIELDS]
            if mipep.is_mipep_article(art) else [],
        }
        qfile.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
        (dest / "texto.md").write_text(
            art.full_text + "".join(f"\n\n===== {k} =====\n{v}" for k, v in art.supp_text.items()),
            encoding="utf-8")
        if answered and same_files and not force:
            # só o conjunto de perguntas mudou: mantém as respostas e conta as que faltam
            done = json.loads((dest / "respostas.json").read_text(encoding="utf-8")).get("respostas", {})
            def _irrelevante(qid: str) -> bool:
                # coluna de uma planilha já respondida como "não tem ORFs": nunca é perguntada
                if ":coluna:" not in qid:
                    return False
                return (done.get(qid.split(":coluna:")[0] + ":tem_orfs") or {}).get("escolha") == "NAO"
            novas = [q["id"] for q in rec.questions if q["id"] not in done and not _irrelevante(q["id"])]
            summary.append({"artigo": art.artigo, "estado": "pendente" if novas else "respondido",
                            "perguntas": len(novas)})
            continue
        if answered and not force:
            (dest / "respostas.json").rename(dest / f"respostas.antigo.{int(time.time())}.json")
        summary.append({"artigo": art.artigo, "estado": "pendente", "perguntas": len(rec.questions)})
    return summary


def _default(model_cls, schema):
    if model_cls is Choice:
        opts = (schema or {}).get("properties", {}).get("escolha", {}).get("enum", [])
        return {"escolha": "NENHUMA" if "NENHUMA" in opts else ("NAO" if "NAO" in opts else "INCERTO")}
    if model_cls is LiteralList:
        return {"respostas": []}
    return {"resposta": None, "trecho": None}


class ReplayLLM(LLM):
    """Devolve as respostas que o Claude Code gravou em respostas.json."""

    provider = "claude-code"

    def __init__(self, work_dir: Path):
        super().__init__(model="respostas.json")
        self.work_dir = Path(work_dir)
        self.answers: dict = {}
        self.missing: dict[str, list[str]] = {}
        self.current = ""

    def use_article(self, artigo: str) -> None:
        self.current = artigo
        f = self.work_dir / artigo / "respostas.json"
        if not f.exists():
            raise RuntimeError(f"{artigo}: falta trabalho/{artigo}/respostas.json. Rode /extrair no Claude Code.")
        data = json.loads(f.read_text(encoding="utf-8"))
        self.answers = data.get("respostas", data)
        self.missing[artigo] = []

    def answers_table(self, art, reviewer=None):
        """Tabela (CSV) com cada pergunta, a resposta dada, se ela está no PDF e o veredito."""
        import pandas as pd

        from .validate import _squash

        corpus = _squash(art.full_text + "\n" + "\n".join(art.supp_text.values()))
        qfile = self.work_dir / art.artigo / "perguntas.json"
        perguntas = {}
        if qfile.exists():
            for q in json.loads(qfile.read_text(encoding="utf-8")).get("perguntas", []):
                perguntas[q["id"]] = q
        verdicts = getattr(reviewer, "verdicts", {}) if reviewer is not None else {}
        rows = []
        for qid in list(perguntas) + [k for k in self.answers if k not in perguntas]:
            a = self.answers.get(qid)
            q = perguntas.get(qid, {})
            if not q and qid.startswith("mipep:") and qid.count(":") >= 3:
                _, _, nome, campo = qid.split(":", 3)
                if campo in mipep.MIPEP_FIELDS:
                    q = {"tipo": "literal", "pergunta": mipep.question(campo, nome)}
            if a is None:
                resp, trecho, no_pdf = "", "", "sem resposta"
            elif "escolha" in a:
                resp, trecho, no_pdf = a["escolha"], "", "não se aplica"
            elif "respostas" in a:
                resp, trecho, no_pdf = "; ".join(a["respostas"]), "", \
                    ("sim" if all(_squash(n) in corpus for n in a["respostas"]) else "não")
            else:
                resp, trecho = a.get("resposta") or "", a.get("trecho") or ""
                no_pdf = "vazio" if not resp else ("sim" if _squash(resp) in corpus else "não (descartada)")
            rows.append({"id": qid, "tipo": q.get("tipo", ""), "pergunta": q.get("pergunta", ""),
                         "resposta": resp, "trecho": trecho, "resposta_no_pdf": no_pdf,
                         "veredito_conferente": verdicts.get(qid, "")})
        return pd.DataFrame(rows, columns=["id", "tipo", "pergunta", "resposta", "trecho",
                                           "resposta_no_pdf", "veredito_conferente"])

    def figures_for(self, artigo: str) -> dict:
        from . import figuras
        return figuras.load(self.work_dir, artigo)

    def reviewer_for(self, artigo: str):
        f = self.work_dir / artigo / "conferencia.json"
        return ReplayReviewer(f) if f.exists() else None

    def structured(self, task, system, user, model_cls, schema=None):
        ans = self.answers.get(task)
        self.usage["calls"] += 1
        if ans is None:
            self.missing.setdefault(self.current, []).append(task)
            ans = _default(model_cls, schema)
        try:
            return model_cls.model_validate(ans)
        except Exception:
            self.missing.setdefault(self.current, []).append(f"{task} (formato inválido)")
            return model_cls.model_validate(_default(model_cls, schema))


class ReplayReviewer(LLM):
    """Vereditos do subagente conferente (conferencia.json) e as leituras independentes que
    ele fez das figuras (transcricoes), comparadas com as respostas lidas de figura."""

    provider = "claude-code-conferente"

    def __init__(self, path: Path):
        super().__init__(model="conferencia.json")
        data = json.loads(Path(path).read_text(encoding="utf-8"))
        self.verdicts = data.get("vereditos", data)
        self.transcricoes = data.get("transcricoes", {}) if "vereditos" in data else {}

    @staticmethod
    def answer_id(task: str) -> str:
        # conferir:A:campo:F -> campo:A:F ; conferir:A:T:coluna:F -> tabela:A:T:coluna:F ;
        # conferir:A:orf:N:F -> orf:A:N:F
        rest = task.removeprefix("conferir:")
        art, _, tail = rest.partition(":")
        if tail.startswith("campo:"):
            return f"campo:{art}:{tail.removeprefix('campo:')}"
        if tail.startswith("orf:"):
            return f"orf:{art}:{tail.removeprefix('orf:')}"
        if tail.startswith("mipep:"):
            return f"mipep:{art}:{tail.removeprefix('mipep:')}"
        return f"tabela:{art}:{tail}"

    def structured(self, task, system, user, model_cls, schema=None):
        v = str(self.verdicts.get(self.answer_id(task), "INCERTO")).upper()
        return Choice(escolha=v if v in ("CONFIRMA", "DISCORDA", "INCERTO") else "INCERTO")


def figure_tasks(work_dir: Path, artigo: str) -> list[dict]:
    """Respostas lidas de figura, SEM o valor, para o conferente ler a figura às cegas.
    Grava trabalho/<artigo>/figuras_conferir.json e devolve a lista."""
    d = Path(work_dir) / artigo
    f = d / "respostas.json"
    if not f.exists():
        return []
    ans = json.loads(f.read_text(encoding="utf-8")).get("respostas", {})
    perguntas = {}
    q = d / "perguntas.json"
    if q.exists():
        perguntas = {x["id"]: x.get("pergunta", "") for x in json.loads(q.read_text(encoding="utf-8"))["perguntas"]}
    tasks = []
    for qid, a in ans.items():
        if not isinstance(a, dict) or not a.get("figura") or not a.get("resposta"):
            continue
        pergunta = perguntas.get(qid, "")
        if not pergunta and qid.startswith("mipep:") and qid.count(":") >= 3:
            _, _, nome, campo = qid.split(":", 3)
            if campo in mipep.MIPEP_FIELDS:
                pergunta = mipep.question(campo, nome)
        tasks.append({"id": qid, "pergunta": pergunta, "figura": a["figura"]})
    (d / "figuras_conferir.json").write_text(json.dumps(tasks, ensure_ascii=False, indent=1), encoding="utf-8")
    return tasks
