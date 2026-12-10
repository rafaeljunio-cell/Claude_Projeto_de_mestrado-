"""Extração detalhada de miPEPs (peptídeos codificados em pri-miRNAs), numa planilha à parte.

Mesma regra do resto do pipeline: nada é gerado. Para cada miPEP que o artigo
estudou, cada característica vira UMA pergunta literal (resposta + frase de
origem). O código então:

* descarta toda resposta que não esteja escrita no artigo (texto ou suplementar);
* anota em que página está cada resposta;
* confere a sequência de aminoácidos (só letras de aminoácido, começa com M?),
  o tamanho declarado contra o tamanho contado, e a tradução da sequência de
  nucleotídeos contra a de aminoácidos (Biopython, tabela genética do config);
* procura por expressão regular todos os nomes no formato miPEPxxx no texto e
  avisa se algum citado como resultado deste trabalho ficou fora da lista;
* junta o veredito do conferente (CONFIRMA / DISCORDA / INCERTO) de cada campo.

Saídas: uma linha por miPEP (planilha "miPEPs") e uma linha por campo com o
trecho, a página e o veredito (planilha "Evidências").
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path

import pandas as pd

from . import bio
from .consulta import SYSTEM, LiteralList, ask_literal, chunk_text, retrieve
from .ingest import Article
from .llm import LLM
from .validate import _squash

NA = "NA"

# Palavras que indicam que o artigo trata de miPEPs: só então as perguntas são feitas.
MIPEP_TRIGGER = re.compile(r"miPEP|pri-?miR|primary (?:miRNA|transcript)s? of miRNA|miRNA-encoded peptide", re.I)
MIPEP_KW = (r"miPEP\w*|pri-?miR\w*|primary transcript|miRNA-encoded|encoded peptide|micropeptide|"
            r"synthetic peptide|ORF")
MIPEP_NAME_RE = re.compile(r"\bmiPEP[\s-]?\d+[a-z]?(?:[.-]\d+)?[a-z]?\b", re.I)
AA_RE = re.compile(r"^[ACDEFGHIKLMNPQRSTVWY]+$")

# campo -> (rótulo na planilha, pergunta). {nome} é trocado pelo nome do miPEP.
MIPEP_FIELDS: dict[str, tuple[str, str]] = {
    "especie": ("Espécie", "Em qual espécie (nome científico) o {nome} foi identificado ou estudado?"),
    "pri_mirna": ("pri-miRNA", "Qual pri-miRNA (transcrito primário do miRNA) contém a ORF que codifica o {nome}?"),
    "mirna_maduro": ("miRNA maduro", "Qual miRNA maduro corresponde ao pri-miRNA do {nome}?"),
    "gene_mir": ("Gene MIR / locus", "Qual é o identificador do gene MIR ou do locus que codifica o {nome} "
                 "(ex.: AT1G01183, MtrunA17Chr4g...)?"),
    "posicao_orf": ("Posição da ORF no pri-miRNA", "Onde fica a ORF do {nome} dentro do pri-miRNA "
                    "(ex.: a montante do pré-miRNA, na região 5')?"),
    "sequencia_aa": ("Sequência de aminoácidos", "Qual é a sequência de aminoácidos do {nome}? Copie só as letras."),
    "tamanho_aa": ("Tamanho (aa)", "Quantos aminoácidos tem o {nome}?"),
    "sequencia_nt": ("Sequência de nucleotídeos da ORF", "Qual é a sequência de nucleotídeos da ORF do {nome}?"),
    "codon_inicio": ("Códon de início", "Qual é o códon de início da ORF do {nome} (ex.: ATG)?"),
    "evidencia_traducao": ("Evidência de tradução", "Como o artigo comprovou que a ORF do {nome} é traduzida "
                           "(ex.: fusão GUS/GFP, anticorpo, espectrometria de massas)?"),
    "peptideo_sintetico": ("Tratamento com peptídeo sintético", "Como o peptídeo sintético {nome} foi aplicado "
                           "(ex.: rega, meio de cultura, pulverização, infiltração)?"),
    "concentracao": ("Concentração usada", "Qual concentração do peptídeo {nome} foi usada?"),
    "superexpressao": ("Superexpressão da ORF", "A ORF do {nome} foi superexpressa? Com qual construção ou promotor?"),
    "efeito_pri_mirna": ("Efeito no pri-miRNA", "Qual efeito o {nome} teve no acúmulo do seu pri-miRNA?"),
    "efeito_mirna_maduro": ("Efeito no miRNA maduro", "Qual efeito o {nome} teve no acúmulo do miRNA maduro?"),
    "genes_alvo": ("Genes-alvo afetados", "Quais genes-alvo do miRNA o {nome} afetou de forma significativa? "
                   "Só os genes com diferença significativa segundo o próprio artigo (asterisco ou P-valor "
                   "definidos na legenda, ou frase do texto dizendo que mudaram). Genes medidos sem "
                   "diferença não entram aqui."),
    "genes_alvo_testados": ("Genes-alvo testados", "Quais genes-alvo do miRNA tiveram a expressão medida no "
                            "teste do {nome}, com ou sem diferença? Todos os genes medidos, inclusive os que "
                            "não mudaram."),
    "fenotipo": ("Fenótipo", "Qual fenótipo foi observado com o {nome} (tratamento ou superexpressão)?"),
    "funcao_biologica": ("Função biológica", "Qual função biológica o artigo atribui ao {nome}?"),
    "tecido": ("Tecido / órgão", "Em qual tecido, órgão ou tipo de célula o {nome} foi estudado?"),
    "condicao": ("Condição experimental", "Em qual condição experimental, estresse ou tratamento o {nome} foi testado?"),
    "localizacao_subcelular": ("Localização subcelular", "Em qual compartimento celular o {nome} foi localizado?"),
    "mecanismo": ("Mecanismo de ação", "Qual mecanismo de ação o artigo propõe para o {nome}?"),
    "especificidade": ("Especificidade", "O efeito do {nome} é específico do seu próprio pri-miRNA? O que o "
                       "artigo diz sobre outros miRNAs?"),
    "conservacao": ("Conservação", "O {nome} ou a sua ORF é conservado em outras espécies? Quais?"),
}

# Colunas calculadas pelo código, sem IA
CHECK_COLUMNS = ["tamanho_aa_contado", "comeca_com_M", "traducao_confere", "paginas",
                 "campos_preenchidos", "conferente", "status", "alertas"]
BASE_COLUMNS = ["artigo", "mipep", "origem", "DOI", "paper_title", "especie_artigo"]
MIPEP_COLUMNS = BASE_COLUMNS + list(MIPEP_FIELDS) + CHECK_COLUMNS
EVIDENCE_COLUMNS = ["artigo", "mipep", "campo", "rotulo", "pergunta", "valor", "trecho", "pagina",
                    "resposta_no_pdf", "veredito_conferente"]


def question(campo: str, nome: str) -> str:
    return MIPEP_FIELDS[campo][1].replace("{nome}", nome)


def task_id(artigo: str, nome: str, campo: str) -> str:
    return f"mipep:{artigo}:{nome}:{campo}"


def is_mipep_article(art: Article) -> bool:
    return bool(MIPEP_TRIGGER.search(art.full_text))


def _page_of(art: Article, text: str | None) -> str:
    if not text:
        return NA
    from .figuras import parse_tag
    fig, where, _ = parse_tag(text)
    if fig:
        return f"figura {fig} ({where})"
    t = _squash(text)
    if len(t) < 3:
        return NA
    pages = [str(i) for i, p in enumerate(art.pages, 1) if t in _squash(p)]
    if pages:
        return ",".join(pages)
    for name, s in art.supp_text.items():
        if t in _squash(s):
            return f"suplementar: {name}"
    return NA


@dataclass
class MipepResult:
    rows: list[dict] = field(default_factory=list)
    evidence: list[dict] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)


def _verdict(reviewer, artigo: str, nome: str, campo: str, valor: str, trecho: str | None) -> str:
    if reviewer is None:
        return ""
    if hasattr(reviewer, "verdicts"):  # conferencia.json do Claude Code: campo não conferido fica vazio
        v = str(reviewer.verdicts.get(task_id(artigo, nome, campo), "")).upper()
        return v if v in ("CONFIRMA", "DISCORDA", "INCERTO") else ""
    if not valor:
        return ""
    from .revisao import _ask
    return _ask(reviewer, f"conferir:{artigo}:mipep:{nome}:{campo}",
                f"Peptídeo: {nome}\nCampo: {MIPEP_FIELDS[campo][0]}\nValor extraído: {valor}\n\n"
                f"Evidência do artigo:\n{trecho or valor}")


def extract_mipeps(art: Article, llm: LLM, paper: dict | None = None,
                   max_mipeps: int = 30) -> MipepResult:
    res = MipepResult()
    if not is_mipep_article(art):
        return res
    paper = paper or {}
    chunks = chunk_text(art)
    corpus = art.full_text + "\n" + "\n".join(art.supp_text.values())
    corpus_sq = _squash(corpus)

    # 1) quais miPEPs este trabalho estudou (lista copiada do texto)
    ctx = retrieve(chunks, MIPEP_KW, k=6)
    user = ("Pergunta: Liste os NOMES dos miPEPs (peptídeos codificados por ORFs de pri-miRNAs) que ESTE "
            "trabalho identificou, caracterizou ou testou (ex.: miPEP171b, miPEP858a). Copie cada nome "
            "exatamente como no texto. Não liste miPEPs apenas citados de outros trabalhos (introdução, "
            "discussão). Se não houver, devolva lista vazia.\n\n"
            f"Texto:\n{ctx}")
    names = llm.structured(f"mipeps:{art.artigo}:nomes", SYSTEM, user, LiteralList).respostas
    kept = []
    for n in names:
        n = (n or "").strip()
        if len(n) >= 3 and _squash(n) in corpus_sq:
            kept.append(n)
        elif n:
            res.warnings.append(f"miPEP '{n}' descartado: o nome não está no texto")
    names = list(dict.fromkeys(kept))[:max_mipeps]

    # conferência por código: nomes no formato miPEPxxx que aparecem no texto e não foram listados
    found = {m.group(0).replace(" ", "") for m in MIPEP_NAME_RE.finditer(art.full_text)}
    listed = {_squash(n) for n in names}
    not_listed = sorted(n for n in found if _squash(n) not in listed)
    if not_listed and names:
        res.warnings.append("Nomes de miPEP citados no texto e fora da lista (confira se são deste trabalho): "
                            + ", ".join(not_listed[:15]))

    # 2) cada característica de cada miPEP, uma pergunta por vez
    for nome in names:
        kw = re.escape(nome)
        ctx = retrieve(chunks, kw, k=5) or retrieve(chunks, MIPEP_KW, k=4)
        row = {"artigo": art.artigo, "mipep": nome, "origem": "texto", "DOI": paper.get("DOI") or NA,
               "paper_title": paper.get("paper_title") or NA, "especie_artigo": paper.get("species") or NA}
        alerts: list[str] = []
        pages: set[str] = set()
        for campo in MIPEP_FIELDS:
            val, trecho, why = ask_literal(llm, task_id(art.artigo, nome, campo), question(campo, nome),
                                           ctx, corpus_sq, art.figures)
            if why:
                alerts.append(f"{campo}: resposta descartada")
                res.warnings.append(f"{nome}/{campo}: resposta descartada ({why})")
            row[campo] = val or NA
            page = _page_of(art, trecho or val) if val else NA
            from_fig = page.startswith("figura ")
            if from_fig:
                pages.add(page)
            elif page != NA:
                pages.update(page.split(","))
            res.evidence.append({
                "artigo": art.artigo, "mipep": nome, "campo": campo, "rotulo": MIPEP_FIELDS[campo][0],
                "pergunta": question(campo, nome), "valor": val or NA, "trecho": trecho or NA,
                "pagina": page,
                "resposta_no_pdf": ("figura" if from_fig else "sim") if val else ("descartada" if why else "não informado"),
                "veredito_conferente": NA,
            })

        # 3) conferências por código
        status = _check_row(row, alerts)
        filled = sum(row[c] != NA for c in MIPEP_FIELDS)
        row["campos_preenchidos"] = f"{filled}/{len(MIPEP_FIELDS)}"
        row["paginas"] = ",".join(sorted(pages, key=lambda p: (len(p), p))) or NA
        row["_alerts"], row["_status"] = alerts, status
        res.rows.append(row)
    return res


def _check_row(row: dict, alerts: list[str]) -> str:
    """Conferências feitas pelo código (sem IA). Devolve ok ou erro; os alertas vão para a lista."""
    aa = bio.clean_aa(row["sequencia_aa"]) if row["sequencia_aa"] != NA else ""
    nt = bio.clean_nt(row["sequencia_nt"]) if row["sequencia_nt"] != NA else ""
    status = "ok"
    if aa and not AA_RE.match(aa):
        alerts.append("sequência de aminoácidos com caracteres inválidos")
        status = "erro"
    row["tamanho_aa_contado"] = str(len(aa)) if aa else NA
    row["comeca_com_M"] = ("sim" if aa.startswith("M") else "não") if aa else NA
    declared = re.search(r"\d+", row["tamanho_aa"]) if row["tamanho_aa"] != NA else None
    if aa and declared and int(declared.group(0)) != len(aa):
        alerts.append(f"tamanho declarado ({declared.group(0)} aa) diferente do contado ({len(aa)} aa)")
        status = "erro"
    if nt and aa:
        tr = bio.translate(nt)
        ok = tr == aa or bio.translate(nt, start_as_m=False) == aa
        row["traducao_confere"] = "sim" if ok else "não"
        if not ok:
            alerts.append(f"tradução da ORF ({tr[:30]}) não bate com a sequência de aminoácidos")
            status = "erro"
    else:
        row["traducao_confere"] = NA
    if not aa:
        alerts.append("sem sequência de aminoácidos")
    if row["concentracao"] != NA and re.search(r"\d\s*mM\b", row["concentracao"]):
        alerts.append("concentração em mM: confira no PDF, a conversão do texto às vezes troca μM por mM")
    return status


TABLE_FIELDS = {"sequencia_aa": "aa_orf_sequence", "sequencia_nt": "nt_orf_sequence", "tamanho_aa": "aa_orf_length"}


def add_from_records(res: MipepResult, recs: list[dict], artigo: str, paper: dict | None = None) -> MipepResult:
    """Leva para a planilha de miPEPs as linhas de PLANILHAS do artigo cujo identificador ou nome
    contém 'miPEP' (ex.: o catálogo sly-MIPEP10528...). Os valores são copiados da tabela pelo
    código, sem IA; a origem fica registrada. miPEPs já extraídos do texto não são repetidos."""
    paper = paper or {}
    have = {_squash(r["mipep"]) for r in res.rows}
    for rec in recs:
        src = str(rec.get("_source") or "")
        if not src or src == "texto":
            continue
        nome = next((str(rec[k]) for k in ("original_orf_name", "original_orf_id", "orf_name")
                     if rec.get(k) not in (None, "", NA) and re.search(r"mipep", str(rec[k]), re.I)), None)
        if not nome or _squash(nome) in have:
            continue
        have.add(_squash(nome))
        row = {"artigo": artigo, "mipep": nome, "origem": f"planilha: {src}",
               "DOI": paper.get("DOI") or NA, "paper_title": paper.get("paper_title") or NA,
               "especie_artigo": paper.get("species") or NA}
        row.update({c: NA for c in MIPEP_FIELDS})
        for campo, col in TABLE_FIELDS.items():
            v = rec.get(col)
            if v not in (None, "", NA):
                row[campo] = str(v)
        coords = [rec.get(k) for k in ("Chr", "Start", "End", "Strand")]
        if rec.get("Chr") not in (None, "", NA):
            pos = str(rec["Chr"])
            if rec.get("Start") not in (None, "", NA):
                pos += f":{rec['Start']}-{rec.get('End') or '?'}"
            if rec.get("Strand") not in (None, "", NA):
                pos += f"({rec['Strand']})"
            row["posicao_orf"] = pos
        for campo in MIPEP_FIELDS:
            if row[campo] != NA:
                res.evidence.append({
                    "artigo": artigo, "mipep": nome, "campo": campo, "rotulo": MIPEP_FIELDS[campo][0],
                    "pergunta": "copiado da planilha pelo código", "valor": row[campo], "trecho": src,
                    "pagina": "planilha", "resposta_no_pdf": "planilha", "veredito_conferente": NA})
        alerts: list[str] = []
        status = _check_row(row, alerts)
        filled = sum(row[c] != NA for c in MIPEP_FIELDS)
        row["campos_preenchidos"] = f"{filled}/{len(MIPEP_FIELDS)}"
        row["paginas"] = "planilha"
        row["_alerts"], row["_status"] = alerts, status
        res.rows.append(row)
    return res


def finish(res: MipepResult, reviewer=None) -> MipepResult:
    """Junta os vereditos do conferente e fecha o status de cada miPEP.
    Chamado no `montar`, depois que o conferente está disponível."""
    for row in res.rows:
        if "_alerts" not in row:
            continue
        alerts, status = list(row.pop("_alerts")), row.pop("_status")
        verdicts = []
        for ev in res.evidence:
            if ev["mipep"] != row["mipep"] or ev["resposta_no_pdf"] == "planilha":
                continue
            vazio = ev["valor"] == NA
            if ev["resposta_no_pdf"] == "figura":
                # dupla transcrição: o conferente lê a mesma figura sem ver a resposta
                segunda = (getattr(reviewer, "transcricoes", {}) or {}).get(
                    task_id(row["artigo"], row["mipep"], ev["campo"])) if reviewer is not None else None
                if not segunda:
                    alerts.append(f"{ev['campo']}: lido da figura, sem segunda leitura independente")
                elif _squash(str(segunda)) == _squash(ev["valor"]):
                    alerts.append(f"{ev['campo']}: lido da figura; segunda leitura independente confere")
                else:
                    alerts.append(f"{ev['campo']}: lido da figura e a segunda leitura difere "
                                  f"({str(segunda)[:60]}); confira na figura")
                    status = "erro"
            v = _verdict(reviewer, row["artigo"], row["mipep"], ev["campo"], "" if vazio else ev["valor"],
                         None if ev["trecho"] == NA else ev["trecho"])
            if v:
                ev["veredito_conferente"] = v
                verdicts.append(v)
                if v == "DISCORDA":
                    alerts.append(f"{ev['campo']}: conferente diz que o artigo informa (ficou vazio)" if vazio
                                  else f"{ev['campo']}: conferente discorda")
        if status == "ok" and alerts:
            status = "aviso"
        row["conferente"] = (f"{verdicts.count('CONFIRMA')} confirma, {verdicts.count('DISCORDA')} discorda, "
                             f"{verdicts.count('INCERTO')} incerto") if verdicts else NA
        row["status"] = status
        row["alertas"] = " | ".join(alerts) or NA
    return res


def frames(res: MipepResult) -> tuple[pd.DataFrame, pd.DataFrame]:
    finish(res)
    return (pd.DataFrame(res.rows, columns=MIPEP_COLUMNS),
            pd.DataFrame(res.evidence, columns=EVIDENCE_COLUMNS))


FIELD_GUIDE = (
    [("artigo", "Pasta do artigo"), ("mipep", "Nome do miPEP copiado do texto ou da planilha"),
     ("origem", "texto (perguntas campo a campo) ou planilha (linha copiada pelo código)"),
     ("DOI", "DOI do artigo"), ("paper_title", "Título do artigo"), ("especie_artigo", "Espécie do artigo")]
    + [(k, f"{lbl}: copiado do artigo e conferido no PDF") for k, (lbl, _) in MIPEP_FIELDS.items()]
    + [("tamanho_aa_contado", "Calculado pelo código a partir da sequência"),
       ("comeca_com_M", "Calculado pelo código"),
       ("traducao_confere", "A sequência de nucleotídeos traduzida (Biopython) é igual à de aminoácidos?"),
       ("paginas", "Páginas do PDF onde estão as respostas"),
       ("campos_preenchidos", "Quantos campos o artigo informa"),
       ("conferente", "Vereditos do conferente independente"),
       ("status", "ok, aviso ou erro"),
       ("alertas", "Motivos do aviso ou erro")]
)


def write_workbook(mipeps: pd.DataFrame, evid: pd.DataFrame, target: Path) -> None:
    """Planilha Excel com três abas: miPEPs, Evidências e Campos."""
    target.parent.mkdir(parents=True, exist_ok=True)
    rename = {k: lbl for k, (lbl, _) in MIPEP_FIELDS.items()}
    with pd.ExcelWriter(target, engine="openpyxl") as w:
        mipeps.rename(columns=rename).to_excel(w, sheet_name="miPEPs", index=False)
        evid.to_excel(w, sheet_name="Evidências", index=False)
        pd.DataFrame(FIELD_GUIDE, columns=["coluna", "o que é"]).to_excel(w, sheet_name="Campos", index=False)
        for ws in w.book.worksheets:
            ws.freeze_panes = "C2" if ws.title != "Campos" else "A2"
            for col in ws.columns:
                width = max(len(str(c.value or "")) for c in list(col)[:200])
                ws.column_dimensions[col[0].column_letter].width = min(max(12, width + 2), 60)
