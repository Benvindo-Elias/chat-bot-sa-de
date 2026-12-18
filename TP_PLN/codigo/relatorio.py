
from __future__ import annotations

import csv
import json
import sys
from collections import Counter
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from codigo.assistente import carregar_jsonl, get_nlp, settings

DOCS = ROOT / "docs"
FIGURAS = DOCS / "figuras"
CORES = {"bm25": "#4C72B0", "dense": "#DD8452", "hybrid": "#55A868"}
NOMES = {"bm25": "BM25 (clássico)", "dense": "Dense (e5-small)", "hybrid": "Híbrido"}


def dados_json() -> dict:
    return json.loads(settings.results_path.read_text(encoding="utf-8"))


def fig_zipf() -> Path:
    freq: Counter[str] = Counter()
    nlp = get_nlp()
    for reg in carregar_jsonl(settings.corpus_path):
        for t in nlp(f"{reg['titulo']}. {reg['texto']}"):
            if not (t.is_punct or t.is_space or t.is_stop) and t.lemma_.strip():
                freq[t.lemma_.lower().strip()] += 1
    itens = freq.most_common()
    r = np.arange(1, len(itens) + 1, dtype=float)
    v = np.array([c for _, c in itens], dtype=float)
    a, b = np.polyfit(np.log(r), np.log(v), 1)

    fig, ax = plt.subplots(figsize=(8.5, 5.2))
    ax.scatter(r, v, s=16, alpha=0.65, color="#4C72B0", label="Frequência observada")
    ax.plot(r, v[0] / r, "--", color="#C44E52", label="Referência Zipf (1/rank)")
    ax.plot(r, np.exp(b) * r**a, color="#8172B3", label=f"Ajuste log-log (expoente = {a:.2f})")
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xlabel("Rank do lema (log)")
    ax.set_ylabel("Frequência (log)")
    ax.set_title("Distribuição de frequências dos lemas (Lei de Zipf)")
    ax.grid(which="both", alpha=0.25)
    ax.legend(fontsize=8)
    fig.tight_layout()
    destino = FIGURAS / "fig_zipf.png"
    fig.savefig(destino, dpi=200)
    plt.close(fig)
    return destino


def fig_metricas(dados: dict) -> Path:
    metricas = dados["metricas_recuperacao"]
    modos = ["bm25", "dense", "hybrid"]
    medidas = [("recall_at_1", "Recall@1"), ("recall_at_3", "Recall@3"), ("mrr", "MRR")]
    x = np.arange(len(modos))
    fig, ax = plt.subplots(figsize=(8.5, 5))
    for i, (chave, nome) in enumerate(medidas):
        vals = [metricas[m][chave] for m in modos]
        barras = ax.bar(x + (i - 1) * 0.26, vals, 0.26, label=nome)
        for barra, v in zip(barras, vals):
            ax.text(barra.get_x() + barra.get_width() / 2, v + 0.015, f"{v:.1%}" if chave != "mrr" else f"{v:.3f}", ha="center", fontsize=8)
    ax.set_xticks(x)
    ax.set_xticklabels([NOMES[m] for m in modos])
    ax.set_ylim(0, 1.12)
    ax.set_ylabel("Valor")
    n = dados.get("n_respondiveis") or next(iter(metricas.values()))["n_perguntas"]
    ax.set_title(f"Recuperação: BM25 vs. Dense vs. Híbrido ({n} perguntas)")
    ax.legend(ncol=3, loc="lower center")
    ax.grid(axis="y", alpha=0.3)
    fig.tight_layout()
    destino = FIGURAS / "fig_metricas_recuperacao.png"
    fig.savefig(destino, dpi=200)
    plt.close(fig)
    return destino


def fig_temas(dados: dict) -> Path:
    itens = sorted(dados["estatisticas_corpus"]["distribuicao_temas"].items(), key=lambda kv: kv[1])
    fig, ax = plt.subplots(figsize=(8.5, 4.6))
    barras = ax.barh([k for k, _ in itens], [v for _, v in itens], color="#55A868")
    for barra, (_, v) in zip(barras, itens):
        ax.text(v + 0.05, barra.get_y() + barra.get_height() / 2, str(v), va="center", fontsize=9)
    ax.set_xlabel("Documentos")
    ax.set_title(f"Distribuição do corpus por tema ({dados['estatisticas_corpus']['total_documentos']} documentos)")
    ax.set_xlim(0, max(v for _, v in itens) + 0.8)
    ax.grid(axis="x", alpha=0.3)
    fig.tight_layout()
    destino = FIGURAS / "fig_distribuicao_temas.png"
    fig.savefig(destino, dpi=200)
    plt.close(fig)
    return destino


def fig_erros() -> Path:
    with settings.errors_csv_path.open(encoding="utf-8", newline="") as f:
        linhas = [l for l in csv.DictReader(f) if l["origem"] == "ranking"]
    linhas.sort(key=lambda l: float(l["observacao"].split("=")[-1]))
    etiquetas = [f"{l['id']} · {l['modo'].upper()}" for l in linhas]
    vals = [float(l["observacao"].split("=")[-1]) for l in linhas]
    fig, ax = plt.subplots(figsize=(8.5, 4.6))
    barras = ax.barh(etiquetas, vals, color=[CORES.get(l["modo"], "#999") for l in linhas])
    for barra, v in zip(barras, vals):
        ax.text(v + 0.015, barra.get_y() + barra.get_height() / 2, f"{v:.2f}", va="center", fontsize=9)
    ax.set_xlim(0, 1.05)
    ax.set_xlabel("Reciprocal Rank (RR) — 1,0 = documento certo em 1.º")
    ax.set_title("Casos de erro de ranking")
    ax.axvline(1.0, color="#C44E52", linestyle="--")
    ax.grid(axis="x", alpha=0.3)
    fig.tight_layout()
    destino = FIGURAS / "fig_erros_ranking.png"
    fig.savefig(destino, dpi=200)
    plt.close(fig)
    return destino


def gerar_figuras() -> None:
    FIGURAS.mkdir(parents=True, exist_ok=True)
    dados = dados_json()
    for destino in (fig_zipf(), fig_metricas(dados), fig_temas(dados), fig_erros()):
        print(f"Figura: {destino}")


CSS = """
@page { size: A4; margin: 1.7cm; }
body { font-family: Calibri, Segoe UI, Arial, sans-serif; font-size: 12pt; line-height: 1.3; color: #1a1a1a; margin: 0; }
.cover { text-align: center; padding-top: 60px; page-break-after: always; }
.cover h1 { border: none; font-size: 24pt; color: #1f4e79; margin: 0 0 14px; }
.cover .sub { font-size: 12pt; color: #444; margin-bottom: 36px; }
.cover .meta { font-size: 12pt; line-height: 1.8; }
h1 { font-size: 18pt; color: #1f4e79; border-bottom: 2px solid #1f4e79; padding-bottom: 5px; page-break-after: avoid; }
h2 { font-size: 14pt; color: #1f4e79; margin-top: 18px; page-break-after: avoid; }
h3 { font-size: 11.5pt; color: #2e75b6; page-break-after: avoid; }
p { margin: 6px 0; text-align: justify; }
ul, ol { margin: 6px 0 6px 20px; }
table { border-collapse: collapse; width: 100%; margin: 8px 0 12px; font-size: 9pt; }
th { background: #1f4e79; color: #fff; padding: 5px 6px; border: 1px solid #1f4e79; text-align: left; }
td { border: 1px solid #bfbfbf; padding: 4px 6px; vertical-align: top; }
tr:nth-child(even) td { background: #f2f6fa; }
img { max-width: 100%; display: block; margin: 10px auto 4px; page-break-inside: avoid; }
code { background: #f2f2f2; padding: 1px 3px; font-family: Consolas, monospace; font-size: 9pt; }
pre { background: #f7f7f7; border-left: 4px solid #1f4e79; padding: 8px 10px; font-size: 8.5pt; page-break-inside: avoid; }
pre code { background: none; padding: 0; }
blockquote { border-left: 4px solid #2e75b6; background: #eef4fb; margin: 8px 0; padding: 6px 12px; }
.toc { background: #f7f9fc; border: 1px solid #d6e0ea; padding: 10px 16px; margin: 8px 0 16px; page-break-after: always; }
.toc ul { list-style: none; margin-left: 4px; }
.toc li { margin: 2px 0; }
.preencher { background: #fff3b0; border: 1px solid #e0b800; padding: 6px 10px; margin: 8px 0; font-weight: bold; }
"""


def gerar_html(md_path: Path, saida: Path) -> None:
    import markdown

    texto = md_path.read_text(encoding="utf-8")
    linhas = texto.splitlines()
    titulo = linhas[0][2:].strip() if linhas and linhas[0].startswith("# ") else md_path.stem
    corpo = "\n".join(linhas[1:]).strip()
    html_corpo = markdown.markdown(corpo, extensions=["tables", "fenced_code", "sane_lists"])

    capa = f"""
    <div class="cover">
      <img src="figuras/logo_isla_santarem.svg" alt="ISLA Santarém" style="width:150px;margin:0 auto 40px;">
      <div style="letter-spacing:2px;color:#2e75b6;text-transform:uppercase;font-size:12pt;">Projeto Prático de PLN · 2026/2027</div>
      <h1>{titulo}</h1>
      <div class="sub">Linha C — Assistente com RAG · PT-PT · SNS 24 / DGS / INEM / Infarmed</div>
      <div class="meta"><strong>Unidade curricular:</strong> Processamento de Linguagem Natural (PLN)<br>
      <strong>Curso:</strong> CTeSP em Inteligência Artificial · 2.º ano / 1.º semestre<br>
      <strong>Docente:</strong> Pedro Nuno Alexandre Sobreiro<br><br>
      <strong>Grupo 02</strong><br>Djalo Sadjo · João Francisco · Benvindo Elias<br><br>
      ISLA Santarém · 18 de dezembro de 2026</div>
      <div style="margin-top:34px;padding:7px 14px;border:1px solid #2e75b6;display:inline-block;color:#1f4e79;font-size:12pt;">
      Entrega final — 18/12/2026</div>
    </div>"""
    html = f"""<!DOCTYPE html><html lang="pt-PT"><head><meta charset="utf-8"><title>{titulo}</title>
<style>{CSS}</style></head><body>{capa}{html_corpo}</body></html>"""
    saida.write_text(html, encoding="utf-8")

    word = html
    for img in sorted(FIGURAS.glob("*.png")):
        word = word.replace(f'src="figuras/{img.name}"', f'src="{img.as_uri()}"')
    (saida.with_name(saida.stem + "_word.html")).write_text(word, encoding="utf-8")
    print(f"HTML: {saida}")
    print(f"Word: {saida.with_name(saida.stem + '_word.html')}")


def main() -> None:
    gerar_figuras()
    md = DOCS / "relatorio_grupo02.md"
    if md.exists():
        gerar_html(md, DOCS / "relatorio_grupo02.html")
    else:
        print(f"Aviso: {md} ainda não existe; figuras geradas.")


if __name__ == "__main__":
    main()
