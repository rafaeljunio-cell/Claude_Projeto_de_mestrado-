"""Ajudante para quem responde (o Claude Code): grava respostas.json conferindo cada
resposta antes de salvar. Não decide nada do banco: o `montar` confere tudo de novo.

Uso, a partir da raiz do projeto:

    import sys; sys.path.insert(0, "pipeline")
    from sorf_pipeline.respostas import save, L, F, N

    save("P19_Ormancey2021_agronomia",
         {"campo:P19_...:species": L("Arabidopsis thaliana", "frase completa copiada"),
          "orfs:P19_...:nomes": ["AtmiPEP164b"],
          "tabela:P19_...:arquivo.xlsx::Plan1:tem_orfs": "NAO"},
         {"AtmiPEP164b": {"sequencia_aa": F("MRKH...", "Ormancey_p2_img3.png", "legenda copiada"),
                          "pri_mirna": L("pri-miR164b", "frase completa")}})

- L(resposta, trecho): valor copiado do texto (texto.md); resposta e trecho são conferidos.
- F(resposta, figura, legenda): valor lido de uma figura de trabalho/<artigo>/figuras/
  (figuras.json lista todas). A figura precisa existir; a legenda, se houver, é conferida.
- N: o artigo não informa.
- Lista de itens espalhados pelo texto (ex.: genes citados em frases diferentes): use
  L("gene1; gene2; gene3", "uma das frases"); cada item separado por ";" é conferido no texto.
"""

from __future__ import annotations

import json
import re
import unicodedata
from pathlib import Path

from . import mipep

WORK = Path(__file__).resolve().parents[2] / "trabalho"


def sq(s: str) -> str:
    s = unicodedata.normalize("NFKD", s or "")
    s = "".join(c for c in s if not unicodedata.combining(c)).replace("-\n", "")
    # μ conta como "u": "0,1 μM" e "0,1 mM" não podem parecer iguais
    return re.sub(r"[^a-z0-9]", "", s.lower().replace("\u03bc", "u"))


def L(resp, trecho=None) -> dict:
    return {"resposta": resp, "trecho": trecho if trecho is not None else resp}


def F(resp, figura, legenda=None) -> dict:
    return {"resposta": resp, "figura": figura, "trecho": legenda}


N = {"resposta": None, "trecho": None}


def save(art: str, answers: dict, mipep_answers: dict | None = None, work: Path | None = None) -> list[str]:
    """Mescla as respostas em trabalho/<art>/respostas.json e mostra o que não confere.
    mipep_answers: {nome: {campo: L(...)/F(...)}}; campos ausentes viram null."""
    d = Path(work or WORK) / art
    corpus = sq((d / "texto.md").read_text(encoding="utf-8"))
    figs = set()
    if (d / "figuras.json").exists():
        figs = {x["arquivo"] for x in json.loads((d / "figuras.json").read_text(encoding="utf-8"))}
    f = d / "respostas.json"
    data = json.loads(f.read_text(encoding="utf-8")) if f.exists() else {"respostas": {}}
    r = data["respostas"]
    full = dict(answers)
    for nome, campos in (mipep_answers or {}).items():
        for campo in mipep.MIPEP_FIELDS:
            full[mipep.task_id(art, nome, campo)] = campos.get(campo, N)
        extra = set(campos) - set(mipep.MIPEP_FIELDS)
        if extra:
            print("CAMPO DESCONHECIDO", nome, extra)
    bad = 0
    for k, v in full.items():
        if isinstance(v, str):
            v = {"escolha": v}
        elif isinstance(v, list):
            for n in v:
                if sq(n) not in corpus:
                    print("NOME FORA DO TEXTO:", k, n); bad += 1
            v = {"respostas": v}
        elif isinstance(v, dict) and v.get("resposta") and v.get("figura"):
            if v["figura"] not in figs:
                print(f"FIGURA INEXISTENTE: {k}: {v['figura']}"); bad += 1
            if v.get("trecho") and sq(v["trecho"]) not in corpus:
                print(f"LEGENDA FORA DO TEXTO: {k}: {v['trecho'][:120]}"); bad += 1
        elif isinstance(v, dict) and v.get("resposta") and ";" in v["resposta"] and sq(v["resposta"]) not in corpus:
            # lista de itens espalhados pelo texto: cada item é conferido separadamente
            for item in (i.strip() for i in v["resposta"].split(";")):
                if item and sq(item) not in corpus:
                    print(f"ITEM FORA DO TEXTO: {k}: {item}"); bad += 1
            if v.get("trecho") and sq(v["trecho"]) not in corpus:
                print(f"TRECHO FORA DO TEXTO: {k}: {v['trecho'][:120]}"); bad += 1
        elif isinstance(v, dict) and v.get("resposta"):
            for part in ("resposta", "trecho"):
                if sq(v[part]) not in corpus:
                    print(f"{part.upper()} FORA DO TEXTO: {k}: {v[part][:120]}"); bad += 1
            if sq(v["resposta"]) not in sq(v["trecho"]):
                print(f"RESPOSTA NÃO ESTÁ NO TRECHO: {k}"); bad += 1
        r[k] = v
    f.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    q = json.loads((d / "perguntas.json").read_text(encoding="utf-8"))
    faltam = [x["id"] for x in q["perguntas"] if x["id"] not in r]
    print(f"{art}: {len(full)} gravadas, {bad} problemas, {len(r)} no total, faltam {len(faltam)} perguntas fixas")
    return faltam
