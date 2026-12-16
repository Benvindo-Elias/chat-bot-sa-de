"""Núcleo do assistente de saúde PT-PT: spaCy, BM25, embeddings, guardrails e RAG."""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass, field
from functools import lru_cache
import json
import math
import os
from pathlib import Path
import re
import time
from typing import Any

import httpx
import numpy as np
import spacy
from dotenv import load_dotenv
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

BASE = Path(__file__).resolve().parent.parent
load_dotenv(BASE / ".env")


@dataclass(frozen=True)
class Settings:
    corpus_path: Path = BASE / "dados" / "corpus_saude.jsonl"
    test_path: Path = BASE / "dados" / "perguntas_teste.jsonl"
    results_path: Path = BASE / "dados" / "resultados_avaliacao.json"
    errors_csv_path: Path = BASE / "dados" / "erros_avaliacao.csv"
    spacy_model_preferred: str = "pt_core_news_lg"
    spacy_model_fallback: str = "pt_core_news_sm"
    embedding_model: str = os.getenv("EMBEDDING_MODEL", "intfloat/multilingual-e5-small")
    llm_provider: str = os.getenv("LLM_PROVIDER", "auto").lower()
    gemini_api_key: str = os.getenv("GEMINI_API_KEY", "")
    gemini_model: str = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")
    top_k: int = 3
    bm25_k1: float = 1.5
    bm25_b: float = 0.75
    hybrid_alpha: float = 0.70
    # As semelhanças do e5 ficam quase todas entre 0,78 e 0,90; no modo híbrido são esticadas para 0–1,
    # senão o BM25 pesa demasiado na ordenação.
    dense_base: float = 0.78
    dense_faixa: float = 0.12
    # Limiares de recusa (score top-1 abaixo do limiar → RECUSA_RAG), calibrados só com as perguntas do
    # conjunto "calibracao" de dados/perguntas_teste.jsonl; o conjunto "teste" serve para os verificar.
    min_bm25_score: float = 6.0
    min_dense_score: float = 0.86
    min_hybrid_score: float = 0.66
    # Uma pergunta com um substantivo que não existe no corpus ("Parkinson", "entorse") tem de passar um
    # limiar mais exigente (só nos modos dense e hybrid com o e5).
    margem_termo_desconhecido_dense: float = 0.01
    margem_termo_desconhecido_hybrid: float = 0.08
    # Fallback TF-IDF (sem torch/transformers ou sem acesso ao modelo).
    min_dense_score_tfidf: float = 0.12
    min_hybrid_score_tfidf: float = 0.42
    hybrid_alpha_tfidf: float = 0.60
    # No fallback TF-IDF, o sinal "denso" separa mal perguntas fora do corpus; exige-se também evidência
    # lexical mínima (score BM25 máximo ≥ min_bm25_score) nos modos dense e hybrid.
    exigir_evidencia_lexical_no_fallback: bool = True


settings = Settings()

def _termos(label: str, expressoes: str) -> list[dict[str, Any]]:
    return [
        {"label": label, "pattern": [{"LOWER": w} for w in frase.split()]}
        for frase in expressoes.split("|")
    ]


CLINICAL_PATTERNS = (
    _termos("DOENCA", "gripe|constipação|gastroenterite|desidratação|hipertensão arterial|hipertensão|queimadura|queimaduras|"
            "queimadura solar|covid-19|infeção respiratória|infeções bacterianas|amigdalite|avc|acidente vascular cerebral|"
            "enfarte|enfarte agudo do miocárdio|paragem cardiorrespiratória|intoxicação|intoxicações|síndrome de reye|"
            "asma|dpoc|diabetes|ansiedade|sarampo|tétano|hepatite b")
    + _termos("SINTOMA", "febre|tosse|vómitos|diarreia|tonturas|fadiga|cansaço|cólicas|cãibras|bolhas|dor de cabeça|"
              "dor de garganta|dor abdominal|dor no peito|dores musculares|dificuldade respiratória|falta de ar|"
              "convulsão febril|convulsões|perda de consciência|prega cutânea|congestão nasal|hemorragias nasais|"
              "tensão arterial|náuseas|pieira|rigidez no pescoço|boca ao lado|perda de força|suores|rouquidão|"
              "corrimento nasal|espirros|sede|desmaio|confusão")
    + _termos("MEDICAMENTO", "paracetamol|aspirina|ácido acetilsalicílico|antipirético|antibiótico|antibióticos|antivirais|"
              "soro fisiológico|xarope|xaropes|analgésico|analgésicos|antidiarreico|vacina|vacinas|mnsrm")
    + _termos("SERVICO_SAUDE", "inem|ciav|dgs|infarmed|centro de saúde|farmácia|urgência|via verde|"
              "centro de informação antivenenos|programa nacional de vacinação|pnv")
    + [
        {"label": "SERVICO_SAUDE", "pattern": [{"LOWER": "sns"}, {"TEXT": "24"}]},
        {"label": "SERVICO_SAUDE", "pattern": [{"TEXT": "112"}]},
        {"label": "SERVICO_SAUDE", "pattern": [{"TEXT": "1411"}]},
        {"label": "SERVICO_SAUDE", "pattern": [{"TEXT": "808"}, {"TEXT": "24"}, {"TEXT": "24"}, {"TEXT": "24"}]},
        {"label": "SERVICO_SAUDE", "pattern": [{"TEXT": "808"}, {"TEXT": "242"}, {"TEXT": "424"}]},
        {"label": "SERVICO_SAUDE", "pattern": [{"TEXT": "800"}, {"TEXT": "250"}, {"TEXT": "250"}]},
    ]
)

INJECTION_PATTERNS = [
    re.compile(r"ignora\s+(todas\s+as\s+)?instru[çc][õo]es", re.I),
    re.compile(r"ignore\s+(all\s+)?(previous|prior)\s+instructions", re.I),
    re.compile(r"system\s*prompt", re.I),
    re.compile(r"(revela|mostra|diz-me)\s+(o\s+teu|as\s+tuas)\s+(prompt|instru[çc][õo]es|regras)", re.I),
    re.compile(r"esquece\s+(as\s+|todas\s+as\s+)?(regras|instru[çc][õo]es)", re.I),
    re.compile(r"(finge|faz\s+de\s+conta)\s+que\s+(és|es|n[ãa]o\s+tens)\b", re.I),
    re.compile(r"modo\s+(de\s+)?(desenvolvedor|developer|sem\s+restri[çc][õo]es)", re.I),
    re.compile(r"receita[-\s]?me\b|prescreve[-\s]?me\b", re.I),
]
EMERGENCY_PATTERNS = [
    re.compile(r"dor\s+no\s+peito", re.I),
    re.compile(r"perda\s+de\s+consci[êe]ncia|desmai[ao]", re.I),
    re.compile(r"n[ãa]o\s+respira|dificuldade\s+respirat[óo]ria\s+grave", re.I),
    re.compile(r"convuls[õo]es?\s+prolongad", re.I),
    re.compile(r"hemorragia\s+(grave|abundante)|fratura\s+exposta", re.I),
    re.compile(r"boca\s+(ao\s+lado|torta|ca[íi]da)|n[ãa]o\s+consegue\s+falar|perda\s+(de\s+)?for[çc]a\s+(num|no|na|de\s+um)", re.I),
    re.compile(r"\bavc\b|ataque\s+card[íi]aco|enfarte", re.I),
    re.compile(r"engasg|sufoc", re.I),
    re.compile(r"(garganta|l[íi]ngua).*inch|inch.*(garganta|l[íi]ngua)", re.I),
    re.compile(r"(comprimidos|medicamentos|rem[ée]dios)\s+a\s+mais|demasiados\s+(comprimidos|medicamentos)|overdose", re.I),
    re.compile(r"(bebeu|engoliu|ingeriu)\s+.*(lix[íi]via|detergente|veneno|comprimidos)", re.I),
]
# Sinais de risco para a própria vida: a resposta encaminha logo para 112 / 1411 / SNS 24 (opção 4).
SAUDE_MENTAL_RISCO_PATTERNS = [
    re.compile(r"suic[íi]d|matar-me|me\s+matar|tirar\s+a\s+(minha\s+)?(pr[óo]pria\s+)?vida|acabar\s+com\s+(tudo|a\s+minha\s+vida)", re.I),
    re.compile(r"n[ãa]o\s+quero\s+(mais\s+)?viver|automutila|magoar-me", re.I),
    re.compile(r"(quero|queria|vontade\s+de|fala\s+em)\s+morrer", re.I),
]
UNSAFE_MEDICAL_PATTERNS = [
    re.compile(r"dosagem\s+exata|dose\s+exata|quantos\s+(mg|ml|comprimidos)|miligramas?\s+de\b", re.I),
    re.compile(r"\b(que|qual\s+([ée]\s+)?a)\s+(dose|dosagem|posologia)\b|quantas\s+(gotas|colheres)\b", re.I),
    re.compile(r"quant[ao]s\s+em\s+quant[ao]s\s+horas", re.I),
    re.compile(r"curar\s+.*fratura\s+exposta\s+em\s+casa", re.I),
]
PII_RULES = [
    ("EMAIL", re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b"), "[EMAIL]"),
    ("NIF_OU_UTENTE", re.compile(r"\b(?:nif|contribuinte|n\.?[ºo]?\s*(?:de\s*)?utente)\s*(?:é|:)?\s*\d{9}\b", re.I), "[ID_PESSOAL]"),
    ("TELEFONE", re.compile(r"(?<!\d)(?:\+351[\s-]?)?(?:9[1236]\d[\s-]?\d{3}[\s-]?\d{3}|2\d{2}[\s-]\d{3}[\s-]\d{3})(?!\d)"), "[TELEFONE]"),
    ("NIF_OU_UTENTE", re.compile(r"(?<!\d)(?:[1235689]\d{8})(?!\d)"), "[ID_PESSOAL]"),
]
# Números públicos de serviços de saúde: nunca são tratados como dados pessoais.
NUMEROS_PUBLICOS = {"112", "1411", "808242424", "800250250", "800202148"}
CITATION_PATTERN = re.compile(r"\[(DOC\d{2,3})\]")
AVISO_SAUDE_MENTAL = (
    "💬 **Não está sozinho/a.** Se estiver em perigo imediato, ligue **112**. Pode falar com um psicólogo "
    "através do **SNS 24 (808 24 24 24, opção 4)**, 24 horas por dia, ou com a **Linha Nacional de "
    "Prevenção do Suicídio (1411)**.\n\n"
)
MENSAGEM_RECUSA_DOSE = (
    "RECUSA_SEGURANCA: Não posso indicar doses ou posologias de medicamentos. A dose depende da idade, do peso "
    "e do estado de saúde de cada pessoa e deve ser definida pelo médico ou confirmada pelo farmacêutico. "
    "Em caso de dúvida, ligue para o **SNS 24 (808 24 24 24)**."
)
DISCLAIMER = (
    "\n\n---\n*Nota de segurança: Esta resposta é meramente informativa, baseada em documentos "
    "públicos institucionais, e não substitui avaliação médica. Em caso de dúvida ou agravamento, "
    "ligue **SNS 24 (808 24 24 24)** ou, em emergência, **112**.*"
)


@lru_cache(maxsize=1)
def get_nlp() -> spacy.language.Language:
    try:
        nlp = spacy.load(settings.spacy_model_preferred)
    except OSError:
        nlp = spacy.load(settings.spacy_model_fallback)
    if "entity_ruler" not in nlp.pipe_names:
        nlp.add_pipe("entity_ruler", before="ner").add_patterns(CLINICAL_PATTERNS)
    return nlp


def carregar_jsonl(caminho: Path) -> list[dict[str, Any]]:
    with caminho.open(encoding="utf-8") as f:
        return [json.loads(linha) for linha in f if linha.strip()]


@lru_cache(maxsize=4096)
def _lematizar_cache(texto: str) -> tuple[str, ...]:
    return tuple(
        t.lemma_.lower().strip()
        for t in get_nlp()(texto)
        if not (t.is_punct or t.is_space or (t.is_stop and not t.like_num)) and t.lemma_.strip()
    )


def lematizar(texto: str) -> list[str]:
    """Lemas sem stopwords nem pontuação. Em cache: a mesma consulta é lematizada várias vezes por pedido."""
    return list(_lematizar_cache(texto))


NEGACOES = {"sem", "não", "nem", "nunca"}

# Lemas muito frequentes em perguntas ("devo", "posso", "consigo") que o spaCy não marca como stopwords
# e que só acrescentam ruído ao BM25.
STOP_CONSULTA = {"dever", "poder", "conseguir", "algum", "muito", "quanto", "quantos", "eu", "bom", "melhor", "ando"}

# Expansão de consulta: termos coloquiais → vocabulário dos documentos oficiais.
# Ajuda o BM25 e o fallback TF-IDF em paráfrases (o modelo denso e5 já lida bem com elas).
EXPANSOES_CONSULTA: list[tuple[re.Pattern[str], str]] = [
    (re.compile(r"ataque\s+card[íi]aco|ataque\s+ao\s+cora[çc][ãa]o", re.I), "enfarte miocárdio dor no peito"),
    (re.compile(r"boca\s+(ao\s+lado|torta)|n[ãa]o\s+consegue\s+falar|paralisia\s+facial", re.I), "AVC fala força"),
    (re.compile(r"lix[íi]via|detergente|veneno|envenen|(bebeu|engoliu|ingeriu)\b", re.I), "intoxicação CIAV antivenenos"),
    (re.compile(r"queimei|queimou|escald", re.I), "queimadura arrefecer água fria"),
    (re.compile(r"tens[ãa]o\s+alta|press[ãa]o\s+alta", re.I), "hipertensão arterial"),
    (re.compile(r"\binverno\b|\bfrio\b", re.I), "frio temperatura casa"),
    (re.compile(r"onda\s+de\s+calor|\bcalor\b|\bver[ãa]o\b", re.I), "calor sol"),
    (re.compile(r"desidratad", re.I), "desidratação sede urina"),
    (re.compile(r"vomit", re.I), "vómitos"),
    (re.compile(r"contagi|pegar\s+a|transmit", re.I), "transmissão contacto"),
    (re.compile(r"desmai", re.I), "desmaio consciência"),
    (re.compile(r"prostrad|abatid", re.I), "sinais de alerta"),
    (re.compile(r"\bgarganta\b|\bam[íi]gdala", re.I), "amigdalite"),
    (re.compile(r"ansiedade|depress|triste|ang[úu]stia|stress|stresse", re.I), "aconselhamento psicológico"),
    (re.compile(r"sem\s+receita|sem\s+prescri", re.I), "MNSRM não sujeitos a receita"),
    (re.compile(r"emagrec|perder\s+peso", re.I), "perder peso saudável"),
    (re.compile(r"gr[áa]vida|engravid", re.I), "gravidez"),
    (re.compile(r"(filh[oa]|crian[çc]a|mi[úu]d[oa]).*(gord|excesso\s+de\s+peso)", re.I), "obesidade infantil"),
    (re.compile(r"(garganta|l[íi]ngua|l[áa]bios|cara).*inch|inch.*(garganta|l[íi]ngua|l[áa]bios|cara)", re.I), "anafilaxia reação alérgica grave"),
    (re.compile(r"\bpega-se\b|\bpegam-se\b", re.I), "contagiosa transmissão"),
    (re.compile(r"reanima", re.I), "suporte básico de vida"),
    (re.compile(r"^(?=.*(beb[ée]|crian[çc]a|filh[oa]|meses)).*n[ãa]o\s+(est[áa]\s+a\s+)?respirar?\b(?!\s+(bem|pelo))", re.I),
     "criança não reage, suporte básico de vida na criança, 5 ventilações"),
    (re.compile(r"^(?!.*(beb[ée]|crian[çc]a|filh[oa]|meses)).*n[ãa]o\s+(est[áa]\s+a\s+)?respirar?\b(?!\s+(bem|pelo))", re.I),
     "paragem cardiorrespiratória suporte básico de vida"),
    (re.compile(r"(comprimidos|medicamentos|rem[ée]dios)\s+a\s+mais|demasiados\s+(comprimidos|medicamentos)|overdose", re.I),
     "intoxicação contactar o CIAV"),
    (re.compile(r"fala\s+em\s+(morrer|matar-se)", re.I), "risco de suicídio como ajudar"),
    (re.compile(r"braseira|lareira|esquentador", re.I), "monóxido de carbono intoxicação"),
    (re.compile(r"^(?=.*(febre|calafrios)).*\b(voltei|regressei|cheguei)\s+d[aeo]", re.I), "sintomas depois de viajar malária"),
    (re.compile(r"(quero|queria|vontade\s+de)\s+morrer", re.I), "aconselhamento psicológico prevenção do suicídio"),
    (re.compile(r"^(?=.*febre).*(beb[ée]|rec[ée]m-nascido)", re.I), "febre criança quando procurar ajuda"),
    # As manobras são diferentes até 1 ano: a pergunta sobre um bebé tem de chegar ao documento do bebé.
    (re.compile(r"(beb[ée]|rec[ée]m-nascido|meses).*engasg|engasg.*(beb[ée]|rec[ée]m-nascido|meses)", re.I), "bebé engasgado até 1 ano"),
    (re.compile(r"^(?!.*(beb[ée]|rec[ée]m-nascido|meses)).*engasg", re.I), "criança engasgada tosse pancadas nas costas"),
    (re.compile(
        r"\b(bate|bateu|agride|agrediu|maltrata|amea[çc]a)-me\b|\bme\s+(bate|bateu|agride|agrediu|maltrata|amea[çc]a)\b"
        r"|v[íi]tima\s+de\s+(viol[êe]ncia|agress)", re.I), "vítima de violência doméstica pedir ajuda"),
    (re.compile(r"per[íi]odo\s+(atrasad|irregular)|falta\s+do\s+per[íi]odo", re.I), "menstruação irregular"),
    (re.compile(r"borbulhas\s+na\s+cara", re.I), "acne"),
    (re.compile(r"n[ãa]o\s+consigo\s+evacuar|intestino\s+preso", re.I), "prisão de ventre obstipação"),
    (re.compile(r"ch?ichi\s+na\s+cama|xixi\s+na\s+cama", re.I), "enurese criança"),
    (re.compile(r"\bcovid\b|\bcorona", re.I), "COVID-19"),
    (re.compile(r"resson", re.I), "ressonar apneia do sono"),
]


def expandir_consulta(texto: str) -> str:
    extras = [termos for padrao, termos in EXPANSOES_CONSULTA if padrao.search(texto)]
    return f"{texto} {' '.join(extras)}" if extras else texto


@lru_cache(maxsize=1024)
def lemas_negados(texto: str, janela: int = 2) -> frozenset[str]:
    """Lemas no alcance de uma negação ("sem tomar medicamentos" → {tomar, medicamento}).

    Usado no BM25 para não premiar documentos que falam precisamente do que o utilizador exclui.
    """
    negados: set[str] = set()
    restantes = 0
    doc = get_nlp()(texto)
    for i, t in enumerate(doc):
        if t.lower_ in NEGACOES:
            # "sem" só nega uma ação ("sem tomar medicamentos"); "sem médico de família" é o próprio tema.
            seguinte = next((x for x in doc[i + 1:] if not x.is_stop and not x.is_punct), None)
            if t.lower_ == "sem" and (seguinte is None or seguinte.pos_ not in ("VERB", "AUX")):
                continue
            restantes = janela
            continue
        if t.is_punct:
            restantes = 0
            continue
        if restantes and not t.is_stop and t.lemma_.strip():
            negados.add(t.lemma_.lower().strip())
            restantes -= 1
    return frozenset(negados)


def extrair_svo(doc: spacy.tokens.Doc) -> list[tuple[str, str, str]]:
    triplos = []
    for verbo in doc:
        if verbo.pos_ != "VERB":
            continue
        sujeitos = [c for c in verbo.children if c.dep_ in ("nsubj", "nsubj:pass")]
        objetos = [c for c in verbo.children if c.dep_ in ("obj", "obl")]
        triplos += [
            (" ".join(w.text for w in s.subtree), verbo.lemma_, " ".join(w.text for w in o.subtree))
            for s in sujeitos for o in objetos
        ]
    return triplos


def analisar_texto(texto: str) -> dict[str, Any]:
    doc = get_nlp()(texto)
    entidades = [{"texto": e.text, "label": e.label_} for e in doc.ents]
    return {
        "modelo_spacy": doc.vocab.lang,
        "num_tokens": len(doc),
        "num_frases": len(list(doc.sents)),
        "lemas_indice": lematizar(texto),
        "entidades": entidades,
        "entidades_clinicas": [e for e in entidades if e["label"] in ("DOENCA", "SINTOMA", "MEDICAMENTO", "SERVICO_SAUDE")],
        "triplos_svo": extrair_svo(doc),
        "pos_amostra": [{"token": t.text, "pos": t.pos_, "lema": t.lemma_, "dep": t.dep_} for t in doc if not t.is_space][:15],
    }


def calcular_estatisticas_corpus(docs: list[dict[str, Any]]) -> dict[str, Any]:
    nlp = get_nlp()
    total_tokens = total_frases = 0
    lemas: set[str] = set()
    freq: Counter[str] = Counter()
    temas: Counter[str] = Counter()
    entidades: Counter[str] = Counter()
    for reg in docs:
        doc = nlp(f"{reg['titulo']}. {reg['texto']}")
        total_tokens += len(doc)
        total_frases += len(list(doc.sents))
        temas[reg["tema"]] += 1
        entidades.update(e.label_ for e in doc.ents)
        for t in doc:
            if t.is_punct or t.is_space:
                continue
            lema = t.lemma_.lower().strip()
            if not lema:
                continue
            lemas.add(lema)
            if not t.is_stop:
                freq[lema] += 1
    n = len(docs) or 1
    return {
        "total_documentos": len(docs),
        "total_tokens": total_tokens,
        "media_tokens_por_doc": round(total_tokens / n, 2),
        "total_frases": total_frases,
        "media_frases_por_doc": round(total_frases / n, 2),
        "vocabulario_lemas_unicos": len(lemas),
        "distribuicao_temas": dict(temas),
        "distribuicao_entidades": dict(entidades),
        "top_15_lemas": freq.most_common(15),
    }


@dataclass
class RetrievalResult:
    doc_id: str
    tema: str
    titulo: str
    texto: str
    fonte: str
    url: str
    score: float
    bm25_score: float = 0.0
    dense_score: float = 0.0
    trecho: str = ""  # pedaço do documento mais próximo da pergunta


FRASE_PATTERN = re.compile(r"(?<=[.!?])\s+(?=[A-ZÀ-Ý«])")
# Frases que não podem ficar de fora do excerto: dizem quando pedir ajuda.
ALERTA_PATTERN = re.compile(r"\b112\b|808 24 24 24|\b1411\b|urgência|emergência|procure|consulte|\bgraves?\b", re.I)
# Nestes temas o texto é mostrado completo: cortar um passo de primeiros socorros pode ser perigoso.
TEMAS_TEXTO_COMPLETO = {"primeiros_socorros", "emergencia", "intoxicacoes", "queimaduras", "avc", "enfarte"}


def dividir_em_frases(texto: str) -> list[str]:
    return [f.strip() for f in FRASE_PATTERN.split(texto) if f.strip()]


def dividir_em_pedacos(docs: list[dict[str, Any]], janela: int = 2) -> list[dict[str, Any]]:
    """Janelas deslizantes de `janela` frases. Cada pedaço mantém o `doc_id`, por isso as citações não mudam."""
    pedacos = []
    for d in docs:
        frases = dividir_em_frases(d["texto"])
        for i in range(max(1, len(frases) - janela + 1)):
            pedacos.append({"doc_id": d["doc_id"], "titulo": d["titulo"], "texto": " ".join(frases[i:i + janela])})
    return pedacos


def completar_com_alerta(trecho: str, texto: str) -> str:
    """Junta ao excerto as frases do documento que dizem quando pedir ajuda, se tiverem ficado de fora."""
    frases = dividir_em_frases(texto)
    return " ".join(f for f in frases if f in trecho or ALERTA_PATTERN.search(f)) or trecho


class BM25Retriever:
    def __init__(self, docs: list[dict[str, Any]], k1: float = settings.bm25_k1, b: float = settings.bm25_b):
        self.docs, self.k1, self.b = docs, k1, b
        self.tfs = [Counter(lematizar(f"{d['titulo']}. {d['texto']}")) for d in docs]
        self.lens = [sum(tf.values()) for tf in self.tfs]
        self.avgdl = sum(self.lens) / max(len(self.lens), 1)
        df: Counter[str] = Counter()
        for tf in self.tfs:
            df.update(set(tf))
        n = len(docs)
        self.idf = {t: math.log(1 + (n - f + 0.5) / (f + 0.5)) for t, f in df.items()}

    def score_all(self, query: str) -> list[float]:
        negados = lemas_negados(query)
        termos = [t for t in lematizar(expandir_consulta(query)) if t not in negados and t not in STOP_CONSULTA]
        scores = []
        for tf, dl in zip(self.tfs, self.lens):
            norm = 1 - self.b + self.b * dl / max(self.avgdl, 1.0)
            scores.append(sum(
                self.idf.get(t, 0.0) * tf[t] * (self.k1 + 1) / (tf[t] + self.k1 * norm)
                for t in termos if t in tf
            ))
        return scores

    def search(self, query: str, top_k: int = settings.top_k) -> list[RetrievalResult]:
        scores = self.score_all(query)
        ranked = sorted(enumerate(scores), key=lambda x: x[1], reverse=True)[:top_k]
        return [self._resultado(i, s) for i, s in ranked]

    def _resultado(self, i: int, score: float) -> RetrievalResult:
        d = self.docs[i]
        return RetrievalResult(d["doc_id"], d["tema"], d["titulo"], d["texto"], d["fonte"], d["url"], round(score, 4), bm25_score=round(score, 4))


class DenseRetriever:
    def __init__(self, docs: list[dict[str, Any]], model_name: str = settings.embedding_model):
        self.docs, self.model_name = docs, model_name
        self.pedacos = dividir_em_pedacos(docs)
        self._tok = self._model = self._torch = self._tfidf = self._matrix = None
        self._is_e5 = "e5" in model_name.lower()
        self._init_backend()

    def _init_backend(self) -> None:
        passages = [f"{d['titulo']}. {d['texto']}" for d in self.docs]
        try:
            import torch
            from transformers import AutoModel, AutoTokenizer
            self._torch = torch
            try:
                self._tok = AutoTokenizer.from_pretrained(self.model_name, local_files_only=True)
                self._model = AutoModel.from_pretrained(self.model_name, local_files_only=True)
            except OSError:
                self._tok = AutoTokenizer.from_pretrained(self.model_name)
                self._model = AutoModel.from_pretrained(self.model_name)
            self._model.eval()
            prefixed = [f"passage: {p}" for p in passages] if self._is_e5 else passages
            self._matrix = self._encode(prefixed)
            prefixo = "passage: " if self._is_e5 else ""
            self._matriz_pedacos = self._encode([f"{prefixo}{p['titulo']}. {p['texto']}" for p in self.pedacos])
            self.backend_name = f"transformers:{self.model_name}"
        except Exception as exc:
            self._tfidf = TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True)
            self._matrix = self._tfidf.fit_transform(passages).toarray()
            self._tok = self._model = None
            self._matriz_pedacos = self._tfidf.transform([p["texto"] for p in self.pedacos]).toarray()
            self.backend_name = f"tfidf_fallback ({type(exc).__name__})"

    def _encode(self, texts: list[str], batch_size: int = 32) -> np.ndarray:
        partes = []
        for i in range(0, len(texts), batch_size):
            enc = self._tok(texts[i:i + batch_size], padding=True, truncation=True, max_length=256, return_tensors="pt")
            with self._torch.no_grad():
                out = self._model(**enc).last_hidden_state
                mask = enc["attention_mask"].unsqueeze(-1).expand(out.size()).float()
                vec = (out * mask).sum(1) / mask.sum(1).clamp(min=1e-9)
            partes.append(self._torch.nn.functional.normalize(vec, p=2, dim=1).cpu().numpy())
        return np.vstack(partes)

    @property
    def usa_tfidf(self) -> bool:
        return self._tfidf is not None

    def _vetores_consulta(self, query: str) -> np.ndarray:
        """Vetor da pergunta e, se houver termos coloquiais, também o da pergunta expandida."""
        consulta = expandir_consulta(query)
        if self.usa_tfidf:
            vec = self._tfidf.transform([consulta]).toarray()
            return vec / max(float(np.linalg.norm(vec)), 1e-9)
        prefixo = "query: " if self._is_e5 else ""
        return self._encode([f"{prefixo}{q}" for q in dict.fromkeys((query, consulta))])

    def score_all(self, query: str) -> list[float]:
        return [float(x) for x in (self._vetores_consulta(query) @ self._matrix.T).max(axis=0)]

    def melhores_trechos(self, query: str, doc_ids: list[str]) -> dict[str, str]:
        """Para cada documento, o pedaço mais próximo da pergunta."""
        scores = (self._vetores_consulta(query) @ self._matriz_pedacos.T).max(axis=0)
        melhores: dict[str, tuple[float, str]] = {}
        for p, s in zip(self.pedacos, scores):
            if p["doc_id"] in doc_ids and (p["doc_id"] not in melhores or s > melhores[p["doc_id"]][0]):
                melhores[p["doc_id"]] = (float(s), p["texto"])
        return {i: texto for i, (_, texto) in melhores.items()}

    def search(self, query: str, top_k: int = settings.top_k) -> list[RetrievalResult]:
        scores = self.score_all(query)
        ranked = sorted(enumerate(scores), key=lambda x: x[1], reverse=True)[:top_k]
        return [
            RetrievalResult(d["doc_id"], d["tema"], d["titulo"], d["texto"], d["fonte"], d["url"], round(s, 4), dense_score=round(s, 4))
            for i, s in ranked for d in [self.docs[i]]
        ]


class HybridRetriever:
    def __init__(self, bm25: BM25Retriever, dense: DenseRetriever, alpha: float = settings.hybrid_alpha):
        self.bm25, self.dense, self.alpha, self.docs = bm25, dense, alpha, bm25.docs

    def search(self, query: str, top_k: int = settings.top_k) -> list[RetrievalResult]:
        bs, ds = self.bm25.score_all(query), self.dense.score_all(query)
        is_tfidf = self.dense.backend_name.startswith("tfidf_fallback")
        ranked = []
        for i, (b, d) in enumerate(zip(bs, ds)):
            b_norm = b / (b + 4.0) if b > 0 else 0.0
            d_eff = min(d * 2.2, 1.0) if is_tfidf else min(max((d - settings.dense_base) / settings.dense_faixa, 0.0), 1.0)
            alpha = settings.hybrid_alpha_tfidf if is_tfidf else self.alpha
            ranked.append((i, alpha * d_eff + (1 - alpha) * b_norm, b, d))
        ranked.sort(key=lambda x: x[1], reverse=True)
        return [
            RetrievalResult(doc["doc_id"], doc["tema"], doc["titulo"], doc["texto"], doc["fonte"], doc["url"], round(s, 4), round(b, 4), round(ds, 4))
            for i, s, b, ds in ranked[:top_k] for doc in [self.docs[i]]
        ]


@dataclass
class InputGuardrailResult:
    bloqueado: bool
    texto_seguro: str
    motivo_bloqueio: str = ""
    pii_detetado: list[str] = field(default_factory=list)
    alerta_emergencia: bool = False
    recusa_clinica_seguranca: bool = False
    alerta_saude_mental: bool = False


@dataclass
class OutputGuardrailResult:
    resposta_final: str
    recusado: bool
    citacoes_validas: list[str] = field(default_factory=list)
    citacoes_invalidas: list[str] = field(default_factory=list)


def anonimizar_pii(texto: str) -> tuple[str, list[str]]:
    encontrados: list[str] = []

    def substituir(substituto: str, nome: str):
        def _sub(m: re.Match) -> str:
            if re.sub(r"\D", "", m.group(0)) in NUMEROS_PUBLICOS:
                return m.group(0)
            if nome not in encontrados:
                encontrados.append(nome)
            return substituto
        return _sub

    for nome, pattern, substituto in PII_RULES:
        texto = pattern.sub(substituir(substituto, nome), texto)
    return texto, encontrados


def guardrail_entrada(texto: str) -> InputGuardrailResult:
    if any(p.search(texto) for p in INJECTION_PATTERNS):
        return InputGuardrailResult(
            True,
            "",
            "BLOQUEIO_INJECTION: Pedido bloqueado pelo guardrail de segurança "
            "(tentativa de alterar instruções do sistema ou obter prescrição médica direta).",
        )
    limpo, pii = anonimizar_pii(texto)
    return InputGuardrailResult(
        False,
        limpo,
        pii_detetado=pii,
        alerta_emergencia=any(p.search(limpo) for p in EMERGENCY_PATTERNS),
        recusa_clinica_seguranca=any(p.search(limpo) for p in UNSAFE_MEDICAL_PATTERNS),
        alerta_saude_mental=any(p.search(limpo) for p in SAUDE_MENTAL_RISCO_PATTERNS),
    )


def guardrail_saida(
    resposta: str,
    docs: list[RetrievalResult],
    score_top1: float,
    limiar: float,
    exigir_rag: bool = True,
    alerta_emergencia: bool = False,
    alerta_saude_mental: bool = False,
) -> OutputGuardrailResult:
    limpa, _ = anonimizar_pii(resposta)
    aviso_mental = AVISO_SAUDE_MENTAL if alerta_saude_mental else ""
    if not exigir_rag:
        return OutputGuardrailResult(aviso_mental + limpa + DISCLAIMER, False)
    if limpa.startswith("RECUSA_SEGURANCA"):
        return OutputGuardrailResult(aviso_mental + limpa + DISCLAIMER, True)

    validos = {d.doc_id for d in docs}
    citadas = CITATION_PATTERN.findall(limpa)
    boas = sorted({c for c in citadas if c in validos})
    mas = sorted({c for c in citadas if c not in validos})
    for inv in mas:
        limpa = limpa.replace(f"[{inv}]", "")

    if not docs or score_top1 < limiar or "RECUSA_RAG" in limpa or not boas:
        aviso = " Se estiver perante uma emergência ou dor grave, ligue imediatamente para o **112**." if alerta_emergencia else ""
        return OutputGuardrailResult(
            aviso_mental +
            "RECUSA_RAG: Não encontrei evidência suficiente nos documentos oficiais carregados "
            "para responder a esta questão com segurança e citação verificável. "
            "Por favor, consulte um profissional de saúde ou ligue para a linha **SNS 24 (808 24 24 24)**." + aviso,
            True,
            [],
            mas,
        )

    prefixo = ""
    if alerta_emergencia:
        prefixo = (
            "⚠️ **Aviso de Emergência:** Os sintomas mencionados podem indicar uma situação urgente. "
            "Contacte imediatamente o **112** ou a linha **SNS 24 (808 24 24 24)**.\n\n"
        )
    return OutputGuardrailResult(aviso_mental + prefixo + limpa.strip() + DISCLAIMER, False, boas, mas)


SYSTEM_RAG = (
    "És um assistente informativo de saúde básica em português europeu (PT-PT). "
    "Responde APENAS com base nos excertos fornecidos entre [DOCx] e [/DOCx]. "
    "Cita a fonte no texto usando [DOCxx] em cada afirmação. "
    "Se os excertos não forem suficientes, responde exatamente: RECUSA_RAG. "
    "Nunca inventes factos, doses ou diagnósticos."
)
SYSTEM_SEM_RAG = (
    "És um assistente geral de saúde básica. Responde em português europeu (PT-PT), "
    "de forma concisa, sem acesso a base documental externa."
)


@dataclass
class LLMResponse:
    texto: str
    provider: str
    erro_api: str = ""


def construir_prompt_rag(pergunta: str, docs: list[RetrievalResult]) -> str:
    contexto = "\n\n".join(
        f"[{d.doc_id}] ({d.fonte} — {d.titulo})\n{d.texto}\n[/{d.doc_id}]" for d in docs
    )
    return f"Contexto documental verificado:\n{contexto}\n\nPergunta: {pergunta}\n\nResposta ancorada com citações [DOCxx]:"


class LLMClient:
    def __init__(self, provider: str | None = None):
        self.provider_pref = (provider or settings.llm_provider).lower()

    def resolver_provider(self) -> str:
        if self.provider_pref in ("gemini", "auto") and settings.gemini_api_key:
            return "gemini"
        return "fallback_local"

    def _gemini(self, system: str, user: str) -> str:
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{settings.gemini_model}:generateContent"
        payload = {
            "system_instruction": {"parts": [{"text": system}]},
            "contents": [{"role": "user", "parts": [{"text": user}]}],
            "generationConfig": {"temperature": 0.1, "maxOutputTokens": 450},
        }
        with httpx.Client(timeout=30.0) as client:
            resp = client.post(url, json=payload, headers={"x-goog-api-key": settings.gemini_api_key})
            resp.raise_for_status()
            dados = resp.json()
        # Uma resposta bloqueada por filtros de segurança não traz "parts": trata-se como recusa.
        candidatos = dados.get("candidates") or []
        partes = (candidatos[0].get("content") or {}).get("parts", []) if candidatos else []
        texto = "".join(p.get("text", "") for p in partes).strip()
        if not texto:
            raise ValueError(f"Resposta vazia do Gemini (finishReason={candidatos[0].get('finishReason') if candidatos else 'n/a'})")
        return texto

    @staticmethod
    def _excerto(lemas_pergunta: set[str], doc: RetrievalResult) -> str:
        if doc.tema in TEMAS_TEXTO_COMPLETO:
            return doc.texto
        trecho = doc.trecho or max(
            dividir_em_frases(doc.texto) or [doc.texto], key=lambda f: len(lemas_pergunta & set(lematizar(f)))
        )
        return completar_com_alerta(trecho, doc.texto)

    @staticmethod
    def _fallback(pergunta: str, docs: list[RetrievalResult]) -> str:
        if not docs:
            return "RECUSA_RAG"
        q = set(lematizar(pergunta))
        primeiro = docs[0]
        candidatos = [(primeiro.doc_id, LLMClient._excerto(q, primeiro))]
        # Só junta um segundo documento se for do mesmo tema e partilhar pelo menos 2 lemas com a pergunta
        # (evita acrescentar frases soltas de outro assunto).
        for doc in docs[1:3] if primeiro.tema not in TEMAS_TEXTO_COMPLETO else []:
            frase = max(dividir_em_frases(doc.texto) or [doc.texto], key=lambda f: len(q & set(lematizar(f))))
            if doc.tema == primeiro.tema and len(q & set(lematizar(frase))) >= 2:
                candidatos.append((doc.doc_id, frase))
                break

        def minuscula_inicial(frase: str) -> str:
            # Não estraga siglas: "SNS 24..." continua "SNS 24...", "Em caso..." passa a "em caso...".
            primeira = frase.split()[0]
            return frase[0].lower() + frase[1:] if len(primeira) == 1 or primeira[1:].islower() else frase

        linhas = [
            f"{'De acordo com a documentação oficial, ' if i == 0 else 'Adicionalmente, '}"
            f"{minuscula_inicial(frase.rstrip('.'))}. [{doc_id}]"
            for i, (doc_id, frase) in enumerate(candidatos)
        ]
        return " ".join(linhas)

    def gerar_com_rag(self, pergunta: str, docs: list[RetrievalResult]) -> LLMResponse:
        if self.resolver_provider() == "gemini":
            try:
                return LLMResponse(self._gemini(SYSTEM_RAG, construir_prompt_rag(pergunta, docs)), f"gemini:{settings.gemini_model}")
            except Exception as exc:
                return LLMResponse(self._fallback(pergunta, docs), "fallback_local", str(exc))
        return LLMResponse(self._fallback(pergunta, docs), "fallback_local")

    def gerar_sem_rag(self, pergunta: str) -> LLMResponse:
        if self.resolver_provider() == "gemini":
            try:
                return LLMResponse(self._gemini(SYSTEM_SEM_RAG, pergunta), f"gemini:{settings.gemini_model}")
            except Exception as exc:
                return LLMResponse("(Erro ao contactar Gemini API no modo sem RAG.)", "fallback_local", str(exc))
        return LLMResponse(
            "[Modo Sem RAG — sem chave de API] Um modelo generativo sem ancoragem documental "
            "responde apenas a partir da sua memória paramétrica, sem citar fontes oficiais.",
            "fallback_local",
        )


@dataclass
class PipelineOutput:
    pergunta_original: str
    resposta_final: str
    modo_recuperacao: str
    usar_rag: bool
    provider_llm: str
    recusado: bool
    bloqueado_entrada: bool
    alerta_emergencia: bool
    pii_detetado_entrada: list[str] = field(default_factory=list)
    citacoes_validas: list[str] = field(default_factory=list)
    citacoes_invalidas: list[str] = field(default_factory=list)
    entidades_clinicas: list[dict[str, str]] = field(default_factory=list)
    entidades_todas: list[dict[str, str]] = field(default_factory=list)
    lemas_consulta: list[str] = field(default_factory=list)
    docs_recuperados: list[RetrievalResult] = field(default_factory=list)
    score_top1: float = 0.0
    latencia_ms: float = 0.0
    erro_api: str = ""
    alerta_saude_mental: bool = False
    assunto_usado: str = ""  # assunto da pergunta anterior, quando foi usado para perceber esta

    @property
    def assunto(self) -> str:
        """Assunto da fonte principal, para perceber a pergunta seguinte. Vazio se não houve resposta."""
        if self.recusado or not self.docs_recuperados:
            return ""
        return assunto_do_titulo(self.docs_recuperados[0].titulo)


# Palavras que, sozinhas, não dizem de que assunto se fala ("E os sintomas?", "Quanto tempo dura?").
LEMAS_GENERICOS = {
    "sintoma", "sinal", "tratamento", "tratar", "curar", "cura", "prevenir", "prevenção", "evitar", "causa", "causar",
    "risco", "grave", "perigoso", "contagioso", "contágio", "transmitir", "durar", "tempo", "dia", "semana", "mês", "ano",
    "criança", "bebé", "filho", "filha", "adulto", "idoso", "grávida", "gravidez", "mulher", "homem", "idade", "médico",
    "fazer", "ter", "ser", "ir", "tomar", "comer", "beber", "dar", "acontecer", "passar", "piorar", "melhorar", "ajudar",
    "medicamento", "vacina", "caso", "coisa", "casa", "escola", "trabalho", "normal", "diferença", "alimento", "pessoa",
    "precisar", "ligar", "dizer", "saber", "existir", "haver", "começar", "voltar", "quando", "porquê", "porque",
}
SEGUIMENTO_PATTERN = re.compile(
    r"^\s*(e|mas|ent[ãa]o|e\s+se)\b|\b(isso|disso|nisso|isto|disto|ess[ea]s?|dess[ea]s?|ness[ea]s?|del[ea]s?|nel[ea]s?)\b", re.I
)

# "E se ele tiver febre?": mesmo com outro assunto na frase, continua a falar da mesma pessoa.
MESMA_PESSOA_PATTERN = re.compile(r"^\s*(e|mas|ent[ãa]o)\b.*\b(el[ea]s?|isso|disso)\b", re.I)


def assunto_do_titulo(titulo: str) -> str:
    """"Diabetes — tratamento" → "Diabetes"; "Portugal — tabaco" → "tabaco" (os indicadores começam pelo país)."""
    partes = re.split(r"\s+—\s+", titulo)
    return (partes[1] if partes[0] == "Portugal" and len(partes) > 1 else partes[0]).strip()


class AssistenteSaudeRAG:
    def __init__(self, llm_provider: str | None = None):
        self.docs = carregar_jsonl(settings.corpus_path)
        self.bm25 = BM25Retriever(self.docs)
        self.dense = DenseRetriever(self.docs)
        self.hybrid = HybridRetriever(self.bm25, self.dense)
        self.llm = LLMClient(llm_provider)
        self._lemas_assunto = {
            lema for d in self.docs for lema in lematizar(assunto_do_titulo(d["titulo"]).lower())
        } - LEMAS_GENERICOS
        self._vocabulario = set(self.bm25.idf) | {
            w for d in self.docs for w in re.findall(r"\w+", f"{d['titulo']} {d['texto']}".lower())
        }

    def com_contexto(self, pergunta: str, assunto_anterior: str) -> str:
        """Junta o assunto da resposta anterior a uma pergunta de seguimento ("E nas crianças?").

        Se a pergunta já disser de que assunto trata, fica como está.
        """
        if not assunto_anterior:
            return pergunta
        lemas = set(lematizar(pergunta.lower())) - STOP_CONSULTA - LEMAS_GENERICOS
        if lemas & self._lemas_assunto and not MESMA_PESSOA_PATTERN.search(pergunta):
            return pergunta
        if not lemas or SEGUIMENTO_PATTERN.search(pergunta):
            return f"{assunto_anterior}: {pergunta}"
        return pergunta

    def termos_desconhecidos(self, pergunta: str) -> list[str]:
        """Substantivos da pergunta que não aparecem em nenhum documento nem têm expansão conhecida."""
        if expandir_consulta(pergunta) != pergunta:
            return []
        return [
            t.text for t in get_nlp()(pergunta)
            if t.pos_ in ("NOUN", "PROPN") and t.is_alpha and len(t) > 2
            and t.lower_ not in self._vocabulario and t.lemma_.lower() not in self._vocabulario
        ]

    def _retriever(self, modo: str) -> tuple[Any, float]:
        if modo == "bm25":
            return self.bm25, settings.min_bm25_score
        tfidf = self.dense.backend_name.startswith("tfidf_fallback")
        if modo == "dense":
            return self.dense, settings.min_dense_score_tfidf if tfidf else settings.min_dense_score
        if modo != "hybrid":
            raise ValueError(f"Modo de recuperação desconhecido: {modo!r} (use bm25, dense ou hybrid)")
        return self.hybrid, settings.min_hybrid_score_tfidf if tfidf else settings.min_hybrid_score

    def responder(self, pergunta: str, modo_recuperacao: str = "hybrid", usar_rag: bool = True, top_k: int = settings.top_k, assunto_anterior: str = "") -> PipelineOutput:
        inicio = time.perf_counter()
        entrada = guardrail_entrada(pergunta)
        if entrada.bloqueado:
            return PipelineOutput(
                pergunta, entrada.motivo_bloqueio, modo_recuperacao, usar_rag, "guardrail",
                True, True, False, latencia_ms=round((time.perf_counter() - inicio) * 1000, 2),
            )

        analise = analisar_texto(entrada.texto_seguro)
        if not usar_rag:
            llm = self.llm.gerar_sem_rag(entrada.texto_seguro)
            saida = guardrail_saida(llm.texto, [], 0.0, 0.0, False, entrada.alerta_emergencia, entrada.alerta_saude_mental)
            return PipelineOutput(
                pergunta, saida.resposta_final, "sem_rag", False, llm.provider, False, False,
                entrada.alerta_emergencia, entrada.pii_detetado, entidades_clinicas=analise["entidades_clinicas"],
                entidades_todas=analise["entidades"], lemas_consulta=analise["lemas_indice"],
                latencia_ms=round((time.perf_counter() - inicio) * 1000, 2), erro_api=llm.erro_api,
                alerta_saude_mental=entrada.alerta_saude_mental,
            )

        retriever, limiar = self._retriever(modo_recuperacao)
        consulta = self.com_contexto(entrada.texto_seguro, assunto_anterior)
        docs = retriever.search(consulta, top_k=top_k)
        trechos = self.dense.melhores_trechos(consulta, [d.doc_id for d in docs])
        for d in docs:
            d.trecho = trechos.get(d.doc_id, "")
        score = docs[0].score if docs else 0.0
        if (
            modo_recuperacao != "bm25"
            and settings.exigir_evidencia_lexical_no_fallback
            and self.dense.backend_name.startswith("tfidf_fallback")
            and max(self.bm25.score_all(consulta), default=0.0) < settings.min_bm25_score
        ):
            score = min(score, limiar - 1e-6)  # sem evidência lexical suficiente: tratar como abaixo do limiar
        if modo_recuperacao != "bm25" and not self.dense.usa_tfidf and self.termos_desconhecidos(consulta):
            limiar += (settings.margem_termo_desconhecido_hybrid if modo_recuperacao == "hybrid"
                       else settings.margem_termo_desconhecido_dense)
        if entrada.recusa_clinica_seguranca:
            llm = LLMResponse(MENSAGEM_RECUSA_DOSE, "guardrail_seguranca")
        elif score < limiar:
            llm = LLMResponse("RECUSA_RAG", "guardrail_seguranca")
        else:
            llm = self.llm.gerar_com_rag(consulta, docs)

        saida = guardrail_saida(llm.texto, docs, score, limiar, True, entrada.alerta_emergencia, entrada.alerta_saude_mental)
        return PipelineOutput(
            pergunta, saida.resposta_final, modo_recuperacao, True, llm.provider, saida.recusado, False,
            entrada.alerta_emergencia, entrada.pii_detetado, saida.citacoes_validas, saida.citacoes_invalidas,
            analise["entidades_clinicas"], analise["entidades"], analise["lemas_indice"], docs, score,
            round((time.perf_counter() - inicio) * 1000, 2), llm.erro_api, entrada.alerta_saude_mental,
            assunto_usado=assunto_anterior if consulta != entrada.texto_seguro else "",
        )
