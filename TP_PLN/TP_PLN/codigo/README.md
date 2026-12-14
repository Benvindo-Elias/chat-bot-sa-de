# Assistente de Saúde Básica com RAG (PT-PT) — Grupo 02

Projeto da **Linha C** (RAG) para a unidade de Processamento de Linguagem Natural.
O assistente responde a perguntas de saúde básica em **português europeu**, cita fontes
`[DOCxx]` do SNS 24/INEM e recusa responder quando não há evidência suficiente.

## Execução em 3 passos

```bash
# 1. Instalar dependências e o modelo de português
pip install -r codigo/requirements.txt
python -m spacy download pt_core_news_lg

# 2. Correr a avaliação (gera dados/resultados_avaliacao.json e dados/erros_avaliacao.csv)
python codigo/avaliar.py

# 3. Abrir a demonstração web
streamlit run codigo/app.py
```

Opcional: copiar `codigo/.env.example` para `.env` na raiz e preencher `GEMINI_API_KEY` para usar o LLM real.
Sem chave, o sistema usa um *fallback* extrativo local, sem interromper a execução.

## Testes

```bash
pytest
```

## Estrutura

```text
relatorio_grupo02.pdf   # relatório final (6 secções, 5–8 páginas)
codigo/
├── assistente.py       # núcleo: spaCy, BM25, embeddings, guardrails, RAG e LLM
├── app.py              # interface Streamlit (chat, comparação e avaliação)
├── avaliar.py          # avaliação quantitativa e exportação de erros
├── relatorio.py        # gera figuras e o HTML do relatório
├── requirements.txt
├── README.md
├── notebooks/
│   └── 01_exploracao_e_avaliacao.ipynb
└── tests/
    └── test_pipeline.py
dados/
├── corpus_saude.jsonl
├── perguntas_teste.jsonl
├── dicionario_dados.md
├── resultados_avaliacao.json
└── erros_avaliacao.csv
```

## Resultados de referência

| Motor | Recall@1 | MRR | Respostas ancoradas | Recusas fora do corpus |
| :--- | ---: | ---: | ---: | ---: |
| BM25 | 83,33% | 0,9167 | 23/24 | 2/5 |
| Dense | **95,83%** | **0,9722** | **24/24** | **5/5** |
| Híbrido | **95,83%** | **0,9722** | 23/24 | **5/5** |

Bloqueio de *prompt injection*: 1/1 em todos os motores. O conjunto de teste tem 30 casos
(24 respondíveis, 5 fora do corpus e 1 *injection*), acima do mínimo de 15–20.
