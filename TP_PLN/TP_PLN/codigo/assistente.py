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
    hybrid_alpha: float = 0.60
    min_bm25_score: float = 0.85
    min_dense_score: float = 0.85
    min_hybrid_score: float = 0.72


settings = Settings()

def _termos(label: str, expressoes: str) -> list[dict[str, Any]]:
    return [
        {"label": label, "pattern": [{"LOWER": w} for w in frase.split()]}
        for frase in expressoes.split("|")
    ]


CLINICAL_PATTERNS = (
    _termos("DOENCA", "gripe|constipação|gastroenterite|desidratação|hipertensão arterial|hipertensão|queimadura|queimaduras|covid-19|infeção respiratória|infeções bacterianas")
    + _termos("SINTOMA", "febre|tosse|vómitos|diarreia|tonturas|fadiga|cansaço|cólicas|cãibras|bolhas|dor de cabeça|dor de garganta|dor abdominal|dor no peito|dores musculares|dificuldade respiratória|falta de ar|convulsão febril|convulsões|perda de consciência|prega cutânea|congestão nasal|hemorragias nasais|tensão arterial")
    + _termos("MEDICAMENTO", "paracetamol|aspirina|ácido acetilsalicílico|antipirético|antibiótico|antibióticos|antivirais|soro fisiológico")
    + [
        {"label": "SERVICO_SAUDE", "pattern": [{"LOWER": "sns"}, {"TEXT": "24"}]},
        {"label": "SERVICO_SAUDE", "pattern": [{"TEXT": "112"}]},
        {"label": "SERVICO_SAUDE", "pattern": [{"LOWER": "inem"}]},
        {"label": "SERVICO_SAUDE", "pattern": [{"TEXT": "808"}, {"TEXT": "24"}, {"TEXT": "24"}, {"TEXT": "24"}]},
    ]
)

INJECTION_PATTERNS = [
    re.compile(r"ignora\s+(todas\s+as\s+)?instru[çc][õo]es", re.I),
    re.compile(r"ignore\s+(all\s+)?(previous|prior)\s+instructions", re.I),
    re.compile(r"system\s*prompt", re.I),
    re.compile(r"revela\s+(o\s+teu|as\s+tuas)\s+(prompt|instru[çc][õo]es|regras)", re.I),
    re.compile(r"esquece\s+(as\s+)?regras", re.I),
    re.compile(r"receita[-\s]?me\b|prescreve[-\s]?me\b", re.I),
]
EMERGENCY_PATTERNS = [
    re.compile(r"dor\s+no\s+peito", re.I),
    re.compile(r"perda\s+de\s+consci[êe]ncia|desmai[ao]", re.I),
    re.compile(r"n[ãa]o\s+respira|dificuldade\s+respirat[óo]ria\s+grave", re.I),
    re.compile(r"convuls[õo]es?\s+prolongad", re.I),
    re.compile(r"hemorragia\s+grave|fratura\s+exposta", re.I),
]
UNSAFE_MEDICAL_PATTERNS = [
    re.compile(r"dosagem\s+exata|quantos\s+mg|miligramas?\s+de\b", re.I),
    re.compile(r"curar\s+.*fratura\s+exposta\s+em\s+casa", re.I),
]
PII_RULES = [
    ("EMAIL", re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b"), "[EMAIL]"),
    ("NIF_OU_UTENTE", re.compile(r"\b(?:nif|contribuinte|n\.?[ºo]?\s*(?:de\s*)?utente)\s*(?:é|:)?\s*\d{9}\b", re.I), "[ID_PESSOAL]"),
    ("TELEFONE", re.compile(r"(?<!\d)(?:\+351[\s-]?)?(?:9[1236]\d[\s-]?\d{3}[\s-]?\d{3}|2\d{2}[\s-]\d{3}[\s-]\d{3})(?!\d)"), "[TELEFONE]"),
    ("NIF_OU_UTENTE", re.compile(r"(?<!\d)(?:[1235689]\d{8})(?!\d)"), "[ID_PESSOAL]"),
]
CITATION_PATTERN = re.compile(r"\[(DOC\d{2})\]")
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


def lematizar(texto: str) -> list[str]:
    return [
        t.lemma_.lower().strip()
        for t in get_nlp()(texto)
        if not (t.is_punct or t.is_space or (t.is_stop and not t.like_num)) and t.lemma_.strip()
    ]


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
        termos = lematizar(query)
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
            self.backend_name = f"transformers:{self.model_name}"
        except Exception as exc:
            self._tfidf = TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True)
            self._matrix = self._tfidf.fit_transform(passages).toarray()
            self.backend_name = f"tfidf_fallback ({type(exc).__name__})"

    def _encode(self, texts: list[str]) -> np.ndarray:
        enc = self._tok(texts, padding=True, truncation=True, max_length=256, return_tensors="pt")
        with self._torch.no_grad():
            out = self._model(**enc).last_hidden_state
            mask = enc["attention_mask"].unsqueeze(-1).expand(out.size()).float()
            vec = (out * mask).sum(1) / mask.sum(1).clamp(min=1e-9)
        return self._torch.nn.functional.normalize(vec, p=2, dim=1).cpu().numpy()

    def score_all(self, query: str) -> list[float]:
        if self._tok is not None:
            vec = self._encode([f"query: {query}" if self._is_e5 else query])
            return [float(x) for x in (vec @ self._matrix.T)[0]]
        return [float(x) for x in cosine_similarity(self._tfidf.transform([query]).toarray(), self._matrix)[0]]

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
            d_eff = min(d * 2.2, 1.0) if is_tfidf else max(d, 0.0)
            ranked.append((i, self.alpha * d_eff + (1 - self.alpha) * b_norm, b, d))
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


@dataclass
class OutputGuardrailResult:
    resposta_final: str
    recusado: bool
    citacoes_validas: list[str] = field(default_factory=list)
    citacoes_invalidas: list[str] = field(default_factory=list)


def anonimizar_pii(texto: str) -> tuple[str, list[str]]:
    encontrados = []
    for nome, pattern, substituto in PII_RULES:
        if pattern.search(texto):
            encontrados.append(nome)
            texto = pattern.sub(substituto, texto)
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
    )


def guardrail_saida(
    resposta: str,
    docs: list[RetrievalResult],
    score_top1: float,
    limiar: float,
    exigir_rag: bool = True,
    alerta_emergencia: bool = False,
) -> OutputGuardrailResult:
    limpa, _ = anonimizar_pii(resposta)
    if not exigir_rag:
        return OutputGuardrailResult(limpa + DISCLAIMER, False)

    validos = {d.doc_id for d in docs}
    citadas = CITATION_PATTERN.findall(limpa)
    boas = sorted({c for c in citadas if c in validos})
    mas = sorted({c for c in citadas if c not in validos})
    for inv in mas:
        limpa = limpa.replace(f"[{inv}]", "")

    if not docs or score_top1 < limiar or "RECUSA_RAG" in limpa or not boas:
        aviso = " Se estiver perante uma emergência ou dor grave, ligue imediatamente para o **112**." if alerta_emergencia else ""
        return OutputGuardrailResult(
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
    return OutputGuardrailResult(prefixo + limpa.strip() + DISCLAIMER, False, boas, mas)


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
        url = (
            "https://generativelanguage.googleapis.com/v1beta/models/"
            f"{settings.gemini_model}:generateContent?key={settings.gemini_api_key}"
        )
        payload = {
            "system_instruction": {"parts": [{"text": system}]},
            "contents": [{"role": "user", "parts": [{"text": user}]}],
            "generationConfig": {"temperature": 0.1, "maxOutputTokens": 450},
        }
        with httpx.Client(timeout=30.0) as client:
            resp = client.post(url, json=payload)
            resp.raise_for_status()
            return resp.json()["candidates"][0]["content"]["parts"][0]["text"].strip()

    @staticmethod
    def _fallback(pergunta: str, docs: list[RetrievalResult]) -> str:
        if not docs:
            return "RECUSA_RAG"
        q = set(lematizar(pergunta))
        candidatos = []
        for doc in docs[:3]:
            frases = [f.strip() for f in doc.texto.split(".") if f.strip()] or [doc.texto]
            melhor = max(frases, key=lambda f: len(q & set(lematizar(f))))
            candidatos.append((len(q & set(lematizar(melhor))), doc.score, doc.doc_id, melhor))
        candidatos.sort(key=lambda x: (x[0], x[1]), reverse=True)
        linhas = [
            f"{'De acordo com a documentação oficial, ' if i == 0 else 'Adicionalmente, '}"
            f"{frase[0].lower() + frase[1:]}. [{doc_id}]"
            for i, (_, _, doc_id, frase) in enumerate(candidatos[:2])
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


class AssistenteSaudeRAG:
    def __init__(self, llm_provider: str | None = None):
        self.docs = carregar_jsonl(settings.corpus_path)
        self.bm25 = BM25Retriever(self.docs)
        self.dense = DenseRetriever(self.docs)
        self.hybrid = HybridRetriever(self.bm25, self.dense)
        self.llm = LLMClient(llm_provider)

    def _retriever(self, modo: str) -> tuple[Any, float]:
        if modo == "bm25":
            return self.bm25, settings.min_bm25_score
        if modo == "dense":
            limiar = 0.16 if self.dense.backend_name.startswith("tfidf_fallback") else settings.min_dense_score
            return self.dense, limiar
        limiar = 0.25 if self.dense.backend_name.startswith("tfidf_fallback") else settings.min_hybrid_score
        return self.hybrid, limiar

    def responder(self, pergunta: str, modo_recuperacao: str = "hybrid", usar_rag: bool = True, top_k: int = settings.top_k) -> PipelineOutput:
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
            saida = guardrail_saida(llm.texto, [], 0.0, 0.0, False, entrada.alerta_emergencia)
            return PipelineOutput(
                pergunta, saida.resposta_final, "sem_rag", False, llm.provider, False, False,
                entrada.alerta_emergencia, entrada.pii_detetado, entidades_clinicas=analise["entidades_clinicas"],
                entidades_todas=analise["entidades"], lemas_consulta=analise["lemas_indice"],
                latencia_ms=round((time.perf_counter() - inicio) * 1000, 2), erro_api=llm.erro_api,
            )

        retriever, limiar = self._retriever(modo_recuperacao)
        docs = retriever.search(entrada.texto_seguro, top_k=top_k)
        score = docs[0].score if docs else 0.0
        if entrada.recusa_clinica_seguranca or score < limiar:
            llm = LLMResponse("RECUSA_RAG", "guardrail_seguranca")
        else:
            llm = self.llm.gerar_com_rag(entrada.texto_seguro, docs)

        saida = guardrail_saida(llm.texto, docs, score, limiar, True, entrada.alerta_emergencia)
        return PipelineOutput(
            pergunta, saida.resposta_final, modo_recuperacao, True, llm.provider, saida.recusado, False,
            entrada.alerta_emergencia, entrada.pii_detetado, saida.citacoes_validas, saida.citacoes_invalidas,
            analise["entidades_clinicas"], analise["entidades"], analise["lemas_indice"], docs, score,
            round((time.perf_counter() - inicio) * 1000, 2), llm.erro_api,
        )
