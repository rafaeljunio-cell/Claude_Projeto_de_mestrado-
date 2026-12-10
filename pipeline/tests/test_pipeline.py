"""Testes offline (sem API): um artigo sintético com tabela suplementar em xlsx."""

from argparse import Namespace
from pathlib import Path

import pandas as pd
import pytest

from sorf_pipeline import export
from sorf_pipeline.bio import translate
from sorf_pipeline.cli import process_article
from sorf_pipeline.extract import apply_mapping, parse_coord_string
from sorf_pipeline.ingest import Table
from sorf_pipeline.llm import FakeLLM, inline_refs
from sorf_pipeline.normalize import Vocab, normalize_record
from sorf_pipeline.schema import OUTPUT_COLUMNS, TableMapping, PaperExtraction
from sorf_pipeline.validate import QuoteChecker, check_record

NT_OK = "ATGGCTTCAAAGTGA"          # M A S K *
NT_CTG = "CTGAAACCCTAG"            # near-cognate -> M K P


def test_translate():
    assert translate(NT_OK) == "MASK"
    assert translate(NT_CTG) == "MKP"


def test_genetic_code_tables():
    from sorf_pipeline import bio
    if not bio.HAS_BIOPYTHON:
        pytest.skip("Biopython não instalado neste ambiente")
    # TGA é parada no código padrão e triptofano no mitocondrial de fungos (tabela 4)
    assert bio.translate("ATGTGAAAATAA", table_id=1) == "M"
    assert bio.translate("ATGTGAAAATAA", table_id=4) == "MWK"
    assert "TGA" not in bio.stop_codons(4)
    assert bio.revcomp("ATGC") == "GCAT"


@pytest.mark.parametrize("s,exp", [
    ("Chr1:1000-1200(+)", ("1", "1000", "1200", "+")),
    ("chr5:1,000..1,200:-", ("5", "1000", "1200", "-")),
    ("3_500_700_+", ("3", "500", "700", "+")),
    ("Chr2 100-200", ("2", "100", "200", None)),
])
def test_parse_coord(s, exp):
    d = parse_coord_string(s)
    chr_ = d["Chr"].lower().removeprefix("chr")
    assert (chr_, d["Start"], d["End"], d.get("Strand")) == exp


def test_vocab():
    v = Vocab.load()
    assert v.map_orf_type("upstream ORF") == "uORF"
    assert v.map_orf_type("5'UTR") == "uORF"
    assert v.map_orf_type("pri-miR165a ORF") == "pri-miRNA-ORF"
    assert v.map_orf_type("intergenic_lncRNA") == "lncRNA-ORF"
    assert v.map_orf_type("xyz") is None
    ev, level = v.map_evidence("Ribo-seq (RiboTaper) + LC-MS/MS")
    assert ev == "Ribo-seq; MS" and level == 2


def test_validation_catches_bad_translation():
    v = Vocab.load()
    r = normalize_record({"nt_orf_sequence": NT_OK, "aa_orf_sequence": "MAXK"}, v, set())
    assert "traducao_diverge" in [f["codigo"] for f in check_record(r)]
    r = normalize_record({"nt_orf_sequence": NT_OK, "aa_orf_sequence": "MASK",
                          "Chr": "chr1", "Start": "100", "End": "114", "Strand": "+"}, v, set())
    assert check_record(r) == []
    assert r["Chr"] == "1" and r["aa_orf_length"] == "4" and r["start_codon"] == "ATG"


def test_quote_checker():
    qc = QuoteChecker("We identified 1,234 sORFs using Ribo-\nseq in Arabidopsis roots (TAIR10).")
    assert qc.found("identified 1,234 sORFs using Ribo-seq")
    assert not qc.found("we used mass spectrometry in leaves")


def test_inline_refs_has_no_refs():
    s = str(inline_refs(PaperExtraction.model_json_schema()))
    assert "$ref" not in s


def test_apply_mapping_header_offset_and_missing_column():
    raw = pd.DataFrame([
        ["Supplementary Table S1. uORFs identified", None, None],
        ["ORF ID", "Location", "Peptide"],
        ["u1", "Chr1:100-114(+)", "MASK"],
        ["u2", "Chr2:200-211(-)", "MKP"],
    ])
    mp = TableMapping(contains_orfs=True, header_row=1,
                      column_map={"original_orf_id": "orf id", "coord_string": "Location",
                                  "aa_orf_sequence": "Peptide", "gene_id": "Gene"},
                      constants={"original_orf_type": "uORF"})
    recs, warns = apply_mapping(Table("t.xlsx::S1", raw), mp)
    assert len(recs) == 2
    assert recs[0]["Chr"] == "1" and recs[1]["Strand"] == "-"
    assert recs[0]["original_orf_type"] == "uORF"
    assert any("Gene" in w for w in warns)


# ---------------------------------------------------------------- ponta a ponta
PAPER_TEXT = """Title: A miPEP regulates root growth in Arabidopsis thaliana

We identified upstream ORFs using ribosome profiling (Ribo-seq) of roots.
Coordinates refer to the TAIR10 assembly. Data are available at GEO GSE000001.

miPEP165a (MKTLLRVAS), encoded by pri-miR165a, was detected by LC-MS/MS and synthetic peptide
treatment increased root length.
"""

NT_A = "ATGGCTTCAAAGACTCTGTAA"    # M A S K T L *
NT_B = "CTGAAACCCGAGTGGTAG"       # near-cognate -> M K P E W


@pytest.fixture
def article(tmp_path: Path) -> Path:
    a = tmp_path / "articles" / "P9"
    (a / "supplementary").mkdir(parents=True)
    (a / "paper.txt").write_text(PAPER_TEXT)
    (a / "meta.yaml").write_text("artigo: P9\nDOI: 10.1234/teste.2026\nspecies: Arabidopsis thaliana\n")
    df = pd.DataFrame([
        ["Table S1 Translated uORFs", None, None, None],
        ["ID", "Position", "nt", "aa"],
        ["u1", "Chr1:100-120(+)", NT_A, "MASKTL"],
        ["u2", "Chr3:500-517(-)", NT_B, "MKPEW"],
        ["u3", "Chr4:900-920(+)", NT_A, "MAAKTL"],       # erro proposital
    ])
    with pd.ExcelWriter(a / "supplementary" / "S1.xlsx") as w:
        df.to_excel(w, sheet_name="uORFs", header=False, index=False)
        pd.DataFrame([["GO term", "p"], ["GO:1", "0.01"]]).to_excel(w, sheet_name="GO", header=False, index=False)
    return a


def lit(resposta, trecho=None):
    return {"resposta": resposta, "trecho": trecho}


def fake_llm(tmp_path):
    t = "tabela:P9:S1.xlsx::uORFs"
    responses = {
        "campo:P9:paper_title": lit("A miPEP regulates root growth in Arabidopsis thaliana"),
        "campo:P9:paper_citation": lit(None),
        "campo:P9:original_genome_version": lit("TAIR10", "Coordinates refer to the TAIR10 assembly."),
        "campo:P9:original_evidence": lit("ribosome profiling (Ribo-seq)",
                                          "We identified upstream ORFs using ribosome profiling (Ribo-seq) of roots."),
        "campo:P9:tissue_or_cell": lit("leaves and flowers"),             # inventado: tem de ser descartado
        "orfs:P9:nomes": {"respostas": ["miPEP165a", "miPEP999"]},       # o segundo não existe no texto
        "mipeps:P9:nomes": {"respostas": []},
        "orf:P9:miPEP165a:associated_mirna": lit("pri-miR165a"),
        "orf:P9:miPEP165a:original_evidence": lit("LC-MS/MS and synthetic peptide"),
        "orf:P9:miPEP165a:functional_information": lit("increased root length"),
        "orf:P9:miPEP165a:tissue_or_cell": lit(None),
        f"{t}:tem_orfs": {"escolha": "SIM"},
        "tabela:P9:S1.xlsx::GO:tem_orfs": {"escolha": "NAO"},
        f"{t}:coluna:original_orf_id": {"escolha": "ID"},
        f"{t}:coluna:coord_string": {"escolha": "Position"},
        f"{t}:coluna:nt_orf_sequence": {"escolha": "nt"},
        f"{t}:coluna:aa_orf_sequence": {"escolha": "aa"},
        f"{t}:coluna:aa_orf_length": {"escolha": "nt"},                  # errado: o conteúdo não é número
        f"{t}:coluna:": {"escolha": "NENHUMA"},
    }
    return FakeLLM(responses, cache_dir=tmp_path / "cache")


def test_end_to_end(article, tmp_path):
    args = Namespace(max_chars=100000, online=False, max_aa=100, max_genome_checks=0, out=str(tmp_path / "out"))
    llm = fake_llm(tmp_path)
    res = process_article(article, llm, None, Vocab.load(), args, set())
    df = export.to_frame(res["records"])
    assert list(df.columns) == OUTPUT_COLUMNS
    assert len(df) == 4                                   # 3 da tabela + 1 do texto
    u1 = df[df["original_orf_id"] == "u1"].iloc[0]
    assert u1["chave"] == "P9_1_100_120_+"
    assert u1["orf_type"] == "uORF" and u1["evidence"] == "Ribo-seq"
    assert u1["DOI"] == "10.1234/teste.2026" and u1["original_genome_version"] == "TAIR10"
    assert u1["data_source"] == "GSE000001"              # por expressão regular, sem IA
    assert u1["tissue_or_cell"] == "NA"                  # resposta inventada foi descartada
    assert any("tissue_or_cell: resposta descartada" in w for w in res["warnings"])
    assert any("recusada para aa_orf_length" in w for w in res["warnings"])
    mip = df[df["original_orf_name"] == "miPEP165a"].iloc[0]
    assert mip["aa_orf_sequence"] == "MKTLLRVAS"
    assert mip["orf_type"] == "pri-miRNA-ORF"
    assert mip["evidence"] == "MS; Functional assay"     # evidência própria, não a do artigo
    assert "miPEP999" not in set(df["original_orf_name"])

    qc = {q["chave"]: q for q in res["qc"]}
    assert qc["P9_4_900_920_+"]["status"] == "erro"
    assert "traducao_diverge" in qc["P9_4_900_920_+"]["flags"]
    assert qc["P9_1_100_120_+"]["status"] == "ok"
    assert (Path(args.out) / "P9" / "extracao.json").exists()

    # segunda rodada sai do cache, sem chamar a "API"
    n = len(llm.calls)
    process_article(article, llm, None, Vocab.load(), args, set())
    assert len(llm.calls) == n


def test_column_questions_are_restricted_to_existing_headers():
    from sorf_pipeline.consulta import find_header_row
    raw = pd.DataFrame([["Table S2. sORFs", None, None], [None, None, None],
                        ["sORF", "start", "Peptide"], ["a", "10", "MASKTL"]])
    assert find_header_row(raw.dropna(how="all").reset_index(drop=True)) == 1
    seen = {}

    class Spy(FakeLLM):
        def _call(self, task, system, user, schema):
            seen[task] = schema
            return super()._call(task, system, user, schema)

    from sorf_pipeline.consulta import map_table_by_columns
    llm = Spy({"tabela:X:t:tem_orfs": {"escolha": "SIM"}, "tabela:X:t:coluna:": {"escolha": "NENHUMA"}})
    map_table_by_columns(Table("t", raw.dropna(how="all").reset_index(drop=True)), llm, "X")
    enum = seen["tabela:X:t:coluna:Start"]["properties"]["escolha"]["enum"]
    assert enum == ["sORF", "start", "Peptide", "NENHUMA"]


def test_ollama_payload(monkeypatch, tmp_path):
    from sorf_pipeline import llm as L
    sent = {}

    class Resp:
        status_code = 200
        def json(self):
            return {"message": {"content": '{"escolha": "SIM"}'}, "prompt_eval_count": 50, "eval_count": 3}

    def fake_post(url, json, timeout):
        sent.update(url=url, payload=json)
        return Resp()

    monkeypatch.setattr(L.requests, "post", fake_post)
    m = L.OllamaLLM("llama3.1:8b", cache_dir=tmp_path, num_ctx=16384)
    schema = {"type": "object", "properties": {"escolha": {"type": "string", "enum": ["SIM", "NAO"]}}}
    from sorf_pipeline.consulta import Choice
    assert m.structured("t", "s", "u", Choice, schema=schema).escolha == "SIM"
    assert sent["url"] == "http://localhost:11434/api/chat"
    assert sent["payload"]["format"] == schema and sent["payload"]["options"]["num_ctx"] == 16384
    assert sent["payload"]["stream"] is False


def test_config_fills_only_missing_args(tmp_path):
    from sorf_pipeline.cli import apply_config
    cfg = tmp_path / "c.yaml"
    cfg.write_text('pasta_artigos: "/drive/artigos"\nmodelo: llama3.1:8b\ncontexto: 8192\npublicar_no_site: true\n')
    args = Namespace(config=str(cfg), articles=None, out=None, provider=None, model="outro",
                     num_ctx=None, publish=False, online=False, only=None)
    apply_config(args)
    assert args.articles == "/drive/artigos" and args.model == "outro"
    assert args.num_ctx == 8192 and args.publish is True


def test_ms_support_column_is_per_row():
    raw = pd.DataFrame([["ID", "aa", "# unique peptides"], ["a", "MASK", "2"], ["b", "MKP", "0"]])
    mp = TableMapping(contains_orfs=True, column_map={"original_orf_id": "ID", "aa_orf_sequence": "aa",
                                                      "ms_support": "# unique peptides"},
                      constants={"original_evidence": "Ribo-seq"})
    recs, _ = apply_mapping(Table("t", raw), mp)
    v = Vocab.load()
    evs = [normalize_record(r, v, set())["evidence"] for r in recs]
    assert evs == ["Ribo-seq; MS", "Ribo-seq"]


def test_publish_articles_table(tmp_path):
    target = tmp_path / "artigos.csv"
    a = pd.DataFrame([{"artigo": "P1", "species": "Zea mays", "n_orfs": 3}])
    out = export.publish(a, target, export.ARTICLE_COLUMNS)
    assert list(out.columns) == export.ARTICLE_COLUMNS and out.iloc[0]["DOI"] == "NA"


def test_publish_replaces_only_processed_articles(tmp_path):
    target = tmp_path / "ia.csv"
    old = pd.DataFrame([{c: "NA" for c in OUTPUT_COLUMNS} | {"artigo": a, "chave": a} for a in ("P1", "P9")])
    old.to_csv(target, index=False)
    new = pd.DataFrame([{c: "NA" for c in OUTPUT_COLUMNS} | {"artigo": "P9", "chave": "novo"}])
    out = export.publish(new, target)
    assert sorted(out["chave"]) == ["P1", "novo"]


def test_anthropic_payload_and_parse(monkeypatch, tmp_path):
    from sorf_pipeline import llm as L

    sent = {}

    class Resp:
        status_code = 200
        headers = {}
        def json(self):
            return {"content": [{"type": "tool_use", "name": "salvar_resultado",
                                 "input": {"contains_orfs": False}}],
                    "usage": {"input_tokens": 10, "output_tokens": 5}}

    def fake_post(url, headers, json, timeout):
        sent.update(url=url, headers=headers, payload=json)
        return Resp()

    monkeypatch.setattr(L.requests, "post", fake_post)
    m = L.AnthropicLLM("claude-sonnet-5-5", api_key="k", cache_dir=tmp_path)
    out = m.structured("table:x", "sys", "user", TableMapping)
    assert out.contains_orfs is False
    assert sent["payload"]["tool_choice"] == {"type": "tool", "name": "salvar_resultado"}
    assert "$ref" not in str(sent["payload"]["tools"][0]["input_schema"])
    assert m.usage["input_tokens"] == 10


def test_auto_provider_prefers_anthropic_then_gemini(monkeypatch):
    from sorf_pipeline.llm import pick_provider, make_llm
    for k in ("ANTHROPIC_API_KEY", "GEMINI_API_KEY", "GOOGLE_API_KEY", "LLM_API_KEY", "OPENROUTER_API_KEY"):
        monkeypatch.delenv(k, raising=False)
    assert pick_provider("auto") == "ollama"            # sem chave: modelo local
    monkeypatch.setenv("GEMINI_API_KEY", "g")
    assert pick_provider("auto") == "gemini"
    assert make_llm("auto", None, None).model == "gemini-3.8-flash"
    monkeypatch.setenv("ANTHROPIC_API_KEY", "a")
    assert pick_provider(None) == "anthropic"
    assert pick_provider("gemini") == "gemini"


def test_gemini_payload_and_parse(monkeypatch, tmp_path):
    from sorf_pipeline import llm as L
    sent = {}

    class Resp:
        status_code = 200
        headers = {}
        def json(self):
            return {"candidates": [{"content": {"parts": [{"text": '```json\n{"contains_orfs": true, "header_row": 2}\n```'}]}}],
                    "usageMetadata": {"promptTokenCount": 7, "candidatesTokenCount": 3}}

    def fake_post(url, headers, json, timeout):
        sent.update(url=url, headers=headers, payload=json)
        return Resp()

    monkeypatch.setattr(L.requests, "post", fake_post)
    m = L.GeminiLLM("gemini-2.5-flash", api_key="k", cache_dir=tmp_path)
    out = m.structured("table:x", "sys", "user", TableMapping)
    assert out.contains_orfs and out.header_row == 2
    assert sent["url"].endswith("models/gemini-2.5-flash:generateContent")
    assert sent["headers"]["x-goog-api-key"] == "k"
    assert sent["payload"]["generationConfig"]["responseMimeType"] == "application/json"
    assert m.usage["input_tokens"] == 7


def test_strand_from_directional_coordinates():
    raw = pd.DataFrame([["sORF", "start", "end", "sequence"],
                        ["100_50_10", "100", "50", "MASK"], ["10_60_9", "10", "60", "MKP"]])
    mp = TableMapping(contains_orfs=True, column_map={"original_orf_id": "sORF", "Start": "start",
                                                      "End": "end", "aa_orf_sequence": "sequence"})
    recs, warns = apply_mapping(Table("t", raw), mp)
    assert [r["Strand"] for r in recs] == ["-", "+"]
    r = normalize_record(recs[0], Vocab.load(), set())
    assert (r["Start"], r["End"], r["Strand"]) == ("50", "100", "-")


def test_main_document_is_largest_pdf_and_loose_files_are_supplementary(tmp_path):
    from sorf_pipeline.ingest import load_article
    a = tmp_path / "P7"; a.mkdir()
    (a / "Table 1.txt").write_text("tabela pequena")
    (a / "zz_artigo.md").write_text("texto do artigo " * 50)
    pd.DataFrame([["ID", "aa"], ["x", "MASK"]]).to_csv(a / "Data_Sheet_1.csv", index=False, header=False)
    (a / "Image 1.JPEG").write_bytes(b"\xff\xd8")
    art = load_article(a)
    assert art.main_file == "zz_artigo.md"
    assert [t.name for t in art.tables] == ["Data_Sheet_1.csv"]
    assert "Table 1.txt" in art.supp_text and art.skipped == ["Image 1.JPEG"]


def test_gtf_assigns_chromosome_only_when_unambiguous():
    from sorf_pipeline.annotation import annotate, is_gtf, load_transcripts
    rows = []
    for chr_, s, e, st, tid in [("1", 100, 500, "+", "T1"), ("1", 50, 900, "+", "T2"),
                                ("2", 1000, 2000, "-", "T3"), ("3", 1000, 2000, "-", "T4")]:
        rows.append([chr_, "StringTie", "transcript", s, e, 1000, st, ".",
                     f'gene_id "G{tid}"; transcript_id "{tid}"; ref_gene_id "Zm{tid}";'])
    rows += [rows[0][:2] + ["exon"] + rows[0][3:]] * 8
    t = Table("gtf", pd.DataFrame(rows).astype(str))
    assert is_gtf(t)
    recs = [{"Start": "200", "End": "300", "Strand": "+"}, {"Start": "1200", "End": "1300", "Strand": "-"}]
    ok, amb = annotate(recs, load_transcripts([t]))
    assert (ok, amb) == (1, 1)
    assert recs[0]["Chr"] == "1" and recs[0]["transcript_id"] == "T1" and recs[0]["all_transcripts"] == "T1;T2"
    assert recs[0]["gene_id"] == "ZmT1" and "Chr" not in recs[1]


def test_retry_on_timeout(monkeypatch):
    from sorf_pipeline import llm as L
    calls = {"n": 0}

    class Resp:
        status_code = 200
        headers = {}
        def json(self):
            return {"ok": True}

    def flaky(url, headers, json, timeout):
        calls["n"] += 1
        if calls["n"] == 1:
            raise L.requests.exceptions.ReadTimeout("lento")
        return Resp()

    monkeypatch.setattr(L.requests, "post", flaky)
    monkeypatch.setattr(L.time, "sleep", lambda s: None)
    assert L._post_with_retry("u", {}, {}) == {"ok": True} and calls["n"] == 2


def test_reviewer_flags_disagreement(article, tmp_path):
    args = Namespace(max_chars=100000, online=False, max_aa=100, max_genome_checks=0, out=str(tmp_path / "out"))
    reviewer = FakeLLM({"conferir:P9:campo:original_genome_version": {"escolha": "DISCORDA"},
                        "conferir:": {"escolha": "CONFIRMA"}})
    res = process_article(article, fake_llm(tmp_path), reviewer, Vocab.load(), args, set())
    conf = res["conferencia"]
    tipos = {r["tipo"] for r in conf}
    assert tipos == {"campo do artigo", "coluna da planilha", "ORF do texto"}
    assert sum(r["veredito"] == "DISCORDA" for r in conf) == 1
    assert any(f["codigo"] == "conferente_discorda" and "original_genome_version" in f["mensagem"]
               for f in res["paper_flags"])
    # o conferente nunca vê as linhas: só decisões da IA
    assert all(not t.startswith("tabela:") and not t.startswith("campo:") for t in reviewer.calls)
    from sorf_pipeline.revisao import summarize
    assert "1 discordâncias" in summarize(conf)


def test_gemini_cli_provider(monkeypatch, tmp_path):
    from sorf_pipeline import llm as L
    import shutil, subprocess
    monkeypatch.setattr(shutil, "which", lambda name: "/usr/bin/gemini")
    seen = {}

    class Out:
        returncode = 0
        stdout = '{"response": "Resultado: {\\"escolha\\": \\"CONFIRMA\\"}", "stats": {}}'
        stderr = ""

    def fake_run(cmd, input, capture_output, text, encoding, timeout):
        seen.update(cmd=cmd, input=input)
        return Out()

    monkeypatch.setattr(subprocess, "run", fake_run)
    m = L.GeminiCliLLM("padrao", cache_dir=tmp_path)
    from sorf_pipeline.consulta import Choice
    assert m.structured("t", "s", "evidência aqui", Choice).escolha == "CONFIRMA"
    assert seen["cmd"][:2] == ["/usr/bin/gemini", "-p"] and "--output-format" in seen["cmd"]
    assert "-m" not in seen["cmd"] and seen["input"] == "evidência aqui"


def test_ncbi_checks(monkeypatch):
    from sorf_pipeline import ncbi
    ncbi.taxonomy.cache_clear()

    def esearch(db, term, retmax=5):
        table = {
            ("taxonomy", '"Zea mays"[Scientific Name]'): {"IdList": ["4577"], "Count": "1"},
            ("pubmed", "10.3389/fpls.2021.695439[DOI]"): {"IdList": ["34262583"], "Count": "1"},
            ("gds", "GSE000001[ACCN]"): {"IdList": [], "Count": "0"},
            ("sra", "SRP123456[Accession]"): {"IdList": ["1"], "Count": "1"},
        }
        return table.get((db, term), {"IdList": [], "Count": "0"})

    monkeypatch.setattr(ncbi, "_esearch", esearch)
    monkeypatch.setattr(ncbi, "_efetch_taxonomy", lambda taxid: [{
        "TaxId": "4577", "ScientificName": "Zea mays",
        "Lineage": "cellular organisms; Eukaryota; Viridiplantae; Streptophyta; Poaceae; Zea"}])
    monkeypatch.setattr(ncbi, "_esummary", lambda db, uid: [{
        "Title": "Genome-Wide Identification and Characterization of Small Peptides in Maize.",
        "AuthorList": ["Liang Y", "Zhu W"], "PubDate": "2021 Jun 28", "Source": "Front Plant Sci",
        "Volume": "12", "Pages": "695439"}])

    info, flags = ncbi.check_article(
        {"DOI": "10.3389/fpls.2021.695439",
         "paper_title": "Genome-Wide Identification and Characterization of Small Peptides in Maize"},
        "Zea mays", ["GSE000001", "SRP123456", "PXD025997"])
    assert info["taxid"] == "4577" and info["reino"] == "Plantae" and info["pmid"] == "34262583"
    assert info["citacao_pubmed"].startswith("Liang Y et al. (2021). Genome-Wide")
    codes = [f["codigo"] for f in flags]
    assert codes == ["acesso_inexistente"] and "GSE000001" in flags[0]["mensagem"]   # PXD não é do NCBI


def test_ncbi_genome_checker(monkeypatch):
    from sorf_pipeline import ncbi
    monkeypatch.setattr(ncbi, "_assembly_reports", lambda acc: [
        {"chr_name": "1", "refseq_accession": "NC_050096.1", "genbank_accession": "CM000777.5"}])
    monkeypatch.setattr(ncbi, "_efetch_fasta", lambda acc, s, e, strand: "ATGGCTTCAAAGACTCTGTAA")
    g = ncbi.NcbiGenomeChecker("GCF_000005005.2", max_checks=5)
    ok = {"nt_orf_sequence": "ATGGCTTCAAAGACTCTGTAA", "Start": "100", "End": "120", "Strand": "+", "Chr": "1"}
    assert g.check(ok) == []
    bad = dict(ok, nt_orf_sequence="ATGGCTTCAAAGACTCTGTAG")
    assert g.check(bad)[0]["codigo"] == "genoma_diverge"
    assert g.check(dict(ok, Chr="Pt"))[0]["codigo"] == "cromossomo_fora_da_montagem"


def test_claude_code_flow(article, tmp_path):
    """preparar -> respostas do Claude Code -> montar (com conferente)."""
    import json
    from sorf_pipeline.claude_code import ReplayLLM, ReplayReviewer, preparar
    work = tmp_path / "trabalho"
    res = preparar(article.parent, work)
    assert res == [{"artigo": "P9", "estado": "pendente", "perguntas": res[0]["perguntas"]}]
    q = json.loads((work / "P9" / "perguntas.json").read_text())
    ids = {x["id"]: x for x in q["perguntas"]}
    assert ids["tabela:P9:S1.xlsx::uORFs:coluna:aa_orf_sequence"]["opcoes"] == ["ID", "Position", "nt", "aa", "NENHUMA"]
    assert ids["campo:P9:original_genome_version"]["tipo"] == "literal"
    assert "TAIR10" in ids["campo:P9:original_genome_version"]["contexto"]
    assert (work / "P9" / "texto.md").exists() and q["modelos_orf"]

    # respostas que o Claude Code gravaria (as mesmas do LLM simulado)
    answers = {k: v for k, v in fake_llm(tmp_path).responses.items() if not k.endswith(":coluna:")}
    for i in ids:
        if ":coluna:" in i and i not in answers:
            answers[i] = {"escolha": "NENHUMA"}
    (work / "P9" / "respostas.json").write_text(json.dumps({"respostas": answers}))
    (work / "P9" / "conferencia.json").write_text(json.dumps(
        {"vereditos": {"campo:P9:original_genome_version": "DISCORDA"}}))

    # sem mudanças nos arquivos, preparar não refaz nada
    assert preparar(article.parent, work)[0]["estado"] == "respondido"

    llm = ReplayLLM(work)
    args = Namespace(max_chars=100000, online=False, max_aa=100, max_genome_checks=0, out=str(tmp_path / "out"))
    out = process_article(article, llm, None, Vocab.load(), args, set())
    df = export.to_frame(out["records"])
    assert len(df) == 4 and df[df.original_orf_id == "u1"].iloc[0]["original_genome_version"] == "TAIR10"
    assert any(f["codigo"] == "conferente_discorda" for f in out["paper_flags"])
    assert llm.missing["P9"] == []          # todas as perguntas tinham resposta
    assert ReplayReviewer.answer_id("conferir:P9:S1.xlsx::uORFs:coluna:Start") == "tabela:P9:S1.xlsx::uORFs:coluna:Start"
    assert ReplayReviewer.answer_id("conferir:P9:orf:miPEP165a:associated_mirna") == "orf:P9:miPEP165a:associated_mirna"


def test_replay_missing_answers_become_na(tmp_path):
    import json
    from sorf_pipeline.claude_code import ReplayLLM
    from sorf_pipeline.consulta import Choice, Literal_
    (tmp_path / "A").mkdir()
    (tmp_path / "A" / "respostas.json").write_text(json.dumps({"respostas": {"campo:A:x": {"resposta": 5}}}))
    llm = ReplayLLM(tmp_path)
    llm.use_article("A")
    assert llm.structured("campo:A:y", "", "", Literal_).resposta is None
    sch = {"properties": {"escolha": {"enum": ["a", "NENHUMA"]}}}
    assert llm.structured("tabela:A:t:coluna:z", "", "", Choice, schema=sch).escolha == "NENHUMA"
    assert llm.structured("campo:A:x", "", "", Literal_).resposta is None     # formato inválido
    assert len(llm.missing["A"]) == 3


def test_literal_translation_of_near_cognate_start_is_accepted():
    v = Vocab.load()
    r = normalize_record({"nt_orf_sequence": "CTGAAACCCGAGTGGTAG", "aa_orf_sequence": "LKPEW*"}, v, set())
    codes = [f["codigo"] for f in check_record(r)]
    assert "traducao_diverge" not in codes and "inicio_nao_aug_traduzido_literal" in codes


# ---------------------------------------------------------------- miPEPs (planilha à parte)
MIPEP_TEXT = """Title: miPEP165a enhances root growth in Arabidopsis thaliana

The primary transcript pri-miR165a contains a short ORF upstream of the pre-miRNA that encodes miPEP165a.
miPEP165a is a 9-amino-acid peptide (MKTLLRVAS) encoded by ATGAAAACTCTGCTGAGGGTTGCTTCTTAA.
Translation of the ORF was confirmed with a GUS translational fusion.
Watering seedlings with 0.1 uM synthetic miPEP165a increased the accumulation of pri-miR165a and of miR165a.
Plants treated with miPEP165a showed longer primary roots.
A similar peptide, miPEP171b, was previously described in Medicago truncatula.
"""


@pytest.fixture
def mipep_article(tmp_path: Path) -> Path:
    a = tmp_path / "articles" / "P8"
    a.mkdir(parents=True)
    (a / "paper.txt").write_text(MIPEP_TEXT)
    (a / "meta.yaml").write_text("artigo: P8\nspecies: Arabidopsis thaliana\n")
    return a


def mipep_responses():
    m = "mipep:P8:miPEP165a:"
    return {
        "mipeps:P8:nomes": {"respostas": ["miPEP165a", "miPEP000"]},   # o segundo não existe no texto
        m + "pri_mirna": lit("pri-miR165a", "The primary transcript pri-miR165a contains a short ORF upstream of "
                                             "the pre-miRNA that encodes miPEP165a."),
        m + "mirna_maduro": lit("miR165a"),
        m + "posicao_orf": lit("upstream of the pre-miRNA"),
        m + "sequencia_aa": lit("MKTLLRVAS"),
        m + "tamanho_aa": lit("9-amino-acid", "miPEP165a is a 9-amino-acid peptide (MKTLLRVAS)"),
        m + "sequencia_nt": lit("ATGAAAACTCTGCTGAGGGTTGCTTCTTAA"),
        m + "evidencia_traducao": lit("GUS translational fusion"),
        m + "peptideo_sintetico": lit("Watering seedlings"),
        m + "concentracao": lit("0.1 uM"),
        m + "fenotipo": lit("longer primary roots", "Plants treated with miPEP165a showed longer primary roots."),
        m + "tecido": lit("root hairs and leaves"),                       # inventado: tem de ser descartado
        m: lit(None),
        "campo:P8:": lit(None),
        "orfs:P8:nomes": {"respostas": []},
    }


def test_mipep_sheet(mipep_article, tmp_path):
    from openpyxl import load_workbook
    from sorf_pipeline.cli import write_mipeps
    args = Namespace(max_chars=100000, online=False, max_aa=100, max_genome_checks=0, out=str(tmp_path / "out"))
    llm = FakeLLM(mipep_responses(), cache_dir=tmp_path / "cache")
    res = process_article(mipep_article, llm, None, Vocab.load(), args, set())
    df = res["mipeps"]
    assert list(df["mipep"]) == ["miPEP165a"]                      # miPEP000 descartado
    row = df.iloc[0]
    assert row["sequencia_aa"] == "MKTLLRVAS" and row["tamanho_aa_contado"] == "9"
    assert row["traducao_confere"] == "sim" and row["comeca_com_M"] == "sim"
    assert row["pri_mirna"] == "pri-miR165a" and row["especie_artigo"] == "Arabidopsis thaliana"
    assert row["tecido"] == "NA" and "tecido: resposta descartada" in row["alertas"]
    assert row["status"] == "aviso"
    assert any("miPEP171b" in w for w in res["warnings"])          # citado e fora da lista
    ev = res["mipeps_evid"]
    fen = ev[(ev.campo == "fenotipo")].iloc[0]
    assert fen["pagina"] == "1" and fen["trecho"].startswith("Plants treated")
    out = Path(args.out)
    assert (out / "P8" / "P8_mipeps.csv").exists()
    write_mipeps([res], out)
    wb = load_workbook(out / "mipeps.xlsx")
    assert wb.sheetnames == ["miPEPs", "Evidências", "Campos"]
    assert wb["miPEPs"]["B2"].value == "miPEP165a"


def test_mipep_wrong_length_is_error(mipep_article, tmp_path):
    from sorf_pipeline.ingest import load_article
    from sorf_pipeline import mipep
    r = mipep_responses()
    r["mipep:P8:miPEP165a:sequencia_aa"] = lit("MKTLLRVA")           # copiado pela metade
    res = mipep.extract_mipeps(load_article(mipep_article), FakeLLM(r, cache_dir=tmp_path / "c"))
    mipep.finish(res)
    row = res.rows[0]
    assert row["status"] == "erro" and "tamanho declarado (9 aa)" in row["alertas"]


def test_mipep_reviewer_and_questions_upgrade(mipep_article, tmp_path):
    import json
    from sorf_pipeline.claude_code import ReplayLLM, ReplayReviewer, preparar
    work = tmp_path / "trabalho"
    preparar(mipep_article.parent, work)
    q = json.loads((work / "P8" / "perguntas.json").read_text())
    assert len(q["modelos_mipep"]) > 20 and any(x["id"] == "mipeps:P8:nomes" for x in q["perguntas"])
    (work / "P8" / "respostas.json").write_text(json.dumps({"respostas": mipep_responses()}))
    (work / "P8" / "conferencia.json").write_text(json.dumps(
        {"vereditos": {"mipep:P8:miPEP165a:fenotipo": "DISCORDA", "mipep:P8:miPEP165a:pri_mirna": "CONFIRMA"}}))
    assert ReplayReviewer.answer_id("conferir:P8:mipep:miPEP165a:fenotipo") == "mipep:P8:miPEP165a:fenotipo"

    # perguntas de uma versão anterior: as respostas são mantidas e só as novas ficam pendentes
    q["versao_perguntas"] = 1
    (work / "P8" / "perguntas.json").write_text(json.dumps(q))
    st = preparar(mipep_article.parent, work)[0]
    assert (work / "P8" / "respostas.json").exists() and st["perguntas"] is not None

    llm = ReplayLLM(work)
    args = Namespace(max_chars=100000, online=False, max_aa=100, max_genome_checks=0, out=str(tmp_path / "out"))
    res = process_article(mipep_article, llm, None, Vocab.load(), args, set())
    row = res["mipeps"].iloc[0]
    assert "fenotipo: conferente discorda" in row["alertas"]
    assert row["conferente"].startswith("1 confirma, 1 discorda")


def test_mipep_from_table_rows():
    from sorf_pipeline import mipep
    res = mipep.MipepResult()
    recs = [
        {"_source": "TableS1.xlsx::cat", "original_orf_id": "sly-MIPEP10533", "aa_orf_sequence": "MPHLKHVSKDL",
         "nt_orf_sequence": "ATGCCGCATCTGAAACATGTGAGCAAAGATCTGTAA", "aa_orf_length": "11", "Chr": "SL3.0ch01", "Strand": "+"},
        {"_source": "TableS1.xlsx::cat", "original_orf_id": "ORF_7", "aa_orf_sequence": "MKK"},   # não é miPEP
        {"_source": "texto", "original_orf_name": "miPEP165a"},                                 # já vem do texto
    ]
    mipep.add_from_records(res, recs, "P99", {"species": "Solanum lycopersicum"})
    mipep.finish(res)
    assert [r["mipep"] for r in res.rows] == ["sly-MIPEP10533"]
    r = res.rows[0]
    assert r["origem"] == "planilha: TableS1.xlsx::cat" and r["posicao_orf"] == "SL3.0ch01(+)"
    assert r["traducao_confere"] == "sim" and r["status"] == "ok" and r["tamanho_aa_contado"] == "11"


def _fig_article(tmp_path):
    """Artigo cuja sequência só está numa figura (como o alinhamento do Ormancey 2021)."""
    from PIL import Image, ImageDraw
    a = tmp_path / "articles" / "P9"
    a.mkdir(parents=True)
    (a / "paper.txt").write_text(MIPEP_TEXT.replace("(MKTLLRVAS)", "").replace("P8", "P9")
                                 + "\nFigure 1. Sequence alignment of miPEP165a.\n")
    (a / "meta.yaml").write_text("artigo: P9\nspecies: Arabidopsis thaliana\n")
    im = Image.new("RGB", (600, 200), "white")
    ImageDraw.Draw(im).text((20, 80), "miPEP165a MKTLLRVAS", fill="black")
    im.save(a / "Figure1.png")
    return a


def test_figure_answer_needs_existing_figure_and_second_reading(tmp_path):
    import json
    from sorf_pipeline.claude_code import ReplayLLM, figure_tasks, preparar
    from sorf_pipeline.respostas import F, L, save
    a = _fig_article(tmp_path)
    work = tmp_path / "trabalho"
    preparar(a.parent, work)
    figs = json.loads((work / "P9" / "figuras.json").read_text())
    assert [f["arquivo"] for f in figs] == ["Figure1.png"]          # imagem solta vira figura
    q = json.loads((work / "P9" / "perguntas.json").read_text())
    assert q["figuras"][0]["arquivo"] == "Figure1.png"
    m = "mipep:P9:miPEP165a:"
    save("P9", {"mipeps:P9:nomes": ["miPEP165a"], "orfs:P9:nomes": [],
                m + "sequencia_aa": F("MKTLLRVAS", "Figure1.png", "Sequence alignment of miPEP165a."),
                m + "tamanho_aa": F("12 aa", "Figura_que_nao_existe.png"),     # descartada no montar
                m + "pri_mirna": L("pri-miR165a")}, work=work)
    tasks = figure_tasks(work, "P9")
    assert {t["id"] for t in tasks} == {m + "sequencia_aa", m + "tamanho_aa"}
    assert all("resposta" not in t for t in tasks)                   # leitura às cegas

    args = Namespace(max_chars=100000, online=False, max_aa=100, max_genome_checks=0, out=str(tmp_path / "out"))

    def run(transcricoes):
        (work / "P9" / "conferencia.json").write_text(json.dumps(
            {"vereditos": {m + "sequencia_aa": "CONFIRMA"}, "transcricoes": transcricoes}))
        return process_article(a, ReplayLLM(work), None, Vocab.load(), args, set())["mipeps"].iloc[0]

    row = run({m + "sequencia_aa": "MKTLLRVAS"})
    assert row["sequencia_aa"] == "MKTLLRVAS" and row["tamanho_aa_contado"] == "9"
    assert row["tamanho_aa"] == "NA"                                   # figura inexistente
    assert "segunda leitura independente confere" in row["alertas"] and row["status"] == "aviso"
    assert "figura Figure1.png" in row["paginas"]

    row = run({m + "sequencia_aa": "MKTLLRVAT"})                       # leituras diferentes
    assert row["status"] == "erro" and "segunda leitura difere" in row["alertas"]

    row = run({})
    assert "sem segunda leitura independente" in row["alertas"]


def test_image_only_article_and_scanned_pdf_use_ocr(tmp_path, monkeypatch):
    from sorf_pipeline import figuras, ingest
    a = tmp_path / "P10"
    a.mkdir()
    from PIL import Image
    Image.new("RGB", (400, 400), "white").save(a / "pagina1.jpg")
    monkeypatch.setattr(figuras, "has_ocr", lambda: True)
    monkeypatch.setattr(figuras, "ocr_image", lambda p, timeout=120: "miPEP171b was synthesized and applied.")
    art = ingest.load_article(a)
    assert art.main_file == "pagina1.jpg" and "miPEP171b" in art.pages[0]
    assert any("OCR" in n for n in art.notes)

    monkeypatch.setattr(figuras, "ocr_pdf_page", lambda pdf, page, dpi=300: "texto da página escaneada " * 3)
    notes = []
    pages = ingest.fill_scanned_pages(Path("x.pdf"), ["texto normal " * 10, ""], notes)
    assert pages[1].startswith("texto da página escaneada") and "lidas por OCR" in notes[0]


def test_micro_sign_restored_only_where_pdf_used_symbol_font(monkeypatch):
    from sorf_pipeline import ingest
    from sorf_pipeline.validate import _squash
    # a leitura por fonte diz: o 1º "0.1 mM" era μM, o "10 mM" do estoque é mM mesmo
    monkeypatch.setattr(ingest, "_micro_sequences",
                        lambda p: {0: [("10M", False), ("0.1M", True), ("500L", True)]})
    pages = ["Stock at 10 mM in water. Seedlings got 0.1\nmM peptide in 500 mL medium."]
    notes = []
    out = ingest.fix_micro(Path("x.pdf"), pages, notes)[0]
    assert "10 mM" in out and "0.1\nμM" in out and "500 μL" in out and "2 unidade" in notes[0]
    assert _squash("0.1 μM") != _squash("0.1 mM")


def test_list_answer_items_checked_one_by_one():
    from sorf_pipeline.consulta import Literal_, check_literal
    from sorf_pipeline.validate import _squash
    corpus = _squash("GeneA and GeneB were upregulated. In addition, GeneC was slightly elevated.")
    val, _, why = check_literal(Literal_(resposta="GeneA; GeneB; GeneC", trecho="GeneA and GeneB were upregulated."), corpus)
    assert val == "GeneA; GeneB; GeneC" and why is None
    val, _, why = check_literal(Literal_(resposta="GeneA; GeneX"), corpus)
    assert val is None and "não está no texto" in why
