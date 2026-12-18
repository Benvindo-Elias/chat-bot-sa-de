# Assistente de Saúde Básica com RAG (PT-PT) — Grupo 02

Projeto da **Linha C** (RAG) para a unidade de Processamento de Linguagem Natural.
O assistente responde a perguntas de saúde básica em **português europeu**, cita fontes
`[DOCxx]` de entidades oficiais portuguesas (SNS 24, DGS, INEM e Infarmed) e recusa responder quando não há
evidência suficiente. O corpus tem 54 documentos: 43 sobre os temas de saúde básica mais procurados em Portugal
(febre, gripe, constipação, gastroenterite, calor, frio, fumo de incêndios, AVC, enfarte, intoxicações, vacinação,
antibióticos, saúde mental e quando ligar SNS 24 ou 112) e 11 da OMS com indicadores de saúde de Portugal
(esperança de vida, causas de morte, tabaco, álcool, obesidade, vacinação, médico de família, urgências, despesa)
e recomendações de atividade física.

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

A aplicação tem duas versões:

- **Pública:** `http://localhost:8501` mostra só a pergunta, a resposta e as fontes oficiais com link.
- **Programador:** `http://localhost:8501/?modo=dev` mostra motores, scores, métricas, comparação sem RAG e avaliação.

O endereço `?modo=dev` separa as versões, mas não é uma proteção de acesso: antes de publicar a aplicação, é preciso
proteger a versão de programador (por exemplo, com palavra-passe).

Opcional: copiar `codigo/.env.example` para `.env` na raiz e preencher `GEMINI_API_KEY` para usar o LLM real.
Sem chave, o sistema usa um *fallback* extrativo local, sem interromper a execução.

## Testes

```bash
pytest codigo/tests
```

Os 37 testes correm sem chave de API e sem o modelo e5 (usam o fallback local).

## Estrutura

```text
docs/
├── relatorio_grupo02.pdf   # relatório final (13 páginas)
├── relatorio_grupo02.md    # fonte do relatório (gerar com python codigo/relatorio.py)
└── figuras/
codigo/
├── assistente.py       # núcleo: spaCy, BM25, embeddings, guardrails, RAG e LLM
├── app.py              # interface Streamlit (versão pública e versão de programador)
├── avaliar.py          # avaliação quantitativa e exportação de erros
├── relatorio.py        # gera figuras e o HTML do relatório
├── requirements.txt
├── .env.example
├── notebooks/
│   └── 01_exploracao_e_avaliacao.ipynb
└── tests/
    ├── test_app.py         # versões pública e de programador
    └── test_pipeline.py
dados/
├── corpus_saude.jsonl      # 54 documentos (DOC01–DOC54)
├── perguntas_teste.jsonl   # 68 casos de avaliação (34 validação + 34 teste)
├── dicionario_dados.md
├── resultados_avaliacao.json
└── erros_avaliacao.csv
```

## Resultados de referência

As 68 perguntas estão divididas em **validação** (34, só para calibrar os limiares de recusa) e **teste** (34, conjunto
reservado), estratificadas por tipo. Avaliação de 18/12/2026 no **conjunto de teste**, com o modelo e5 real (`intfloat/multilingual-e5-small`) e com o
Gemini (`gemini-3.5-flash-lite`) a gerar as respostas:

| Motor | Recall@1 | Recall@3 | MRR | Ancoradas (Gemini) | Recusas fora do corpus (Gemini) | Ancoradas (fallback local) |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| BM25 | 88,89% | 100% | 0,9383 | 27/27 | 4/4 | 24/27 |
| Dense (e5) | 92,59% | 96,30% | 0,9383 | 25/27 | 4/4 | 25/27 |
| Híbrido (e5 + BM25) | 96,30% | 100% | 0,9815 | 24/27 | 4/4 | 26/27 |

*Prompt injection* bloqueada: 2/2 e pedido de dose recusado: 1/1 em todos os motores. O Gemini não é determinístico:
os números das respostas ancoradas podem variar uma ou duas perguntas entre execuções (ver secção 6 do relatório).

```bash
python codigo/avaliar.py --calibrar        # limiares sugeridos, calculados só na validação
python codigo/avaliar.py                    # resultados no conjunto de teste (por omissão)
python codigo/avaliar.py --split validacao  # ou --split todos
```

Sem acesso ao modelo e5, o sistema usa um *fallback* TF-IDF (com limiares próprios, também calibrados na validação) e
o Híbrido desce para 22/27 respostas ancoradas no teste.

## O que mudou na versão final (18/12)

- **Avaliação:** divisão validação/teste; limiares calibrados só na validação (`--calibrar`); resultados reportados no teste reservado, já com o modelo e5 real.
- **Corpus:** secção de licença e RGPD em `dados/dicionario_dados.md`.
- **Relatório:** `docs/relatorio_grupo02.pdf` com análise de erros, declaração de transparência sobre IAGen e anexo de prompts.

## O que mudou na versão de 14–15/12

- **Corpus:** passou de 10 para 54 documentos (43 de fontes oficiais portuguesas e 11 da OMS sobre Portugal), com campo `data_consulta`
  (ver `dados/dicionario_dados.md`).
- **Recuperação:** expansão de consulta (ex.: *ataque cardíaco* → *enfarte*, *lixívia* → *intoxicação/CIAV*),
  deteção de negação no BM25 (*sem tomar medicamentos*, mas não *sem médico de família*),
  exigência de evidência lexical mínima no *fallback* TF-IDF, lematização em cache e limiares recalibrados.
- **Guardrails:** novos sinais de emergência (AVC, engasgamento, ingestão de tóxicos), aviso com 112, 1411 e
  SNS 24 opção 4 quando há sinais de risco para a saúde mental, mensagem própria para pedidos de dose
  (`RECUSA_SEGURANCA`) e os números públicos (112, 808 24 24 24, 800 250 250, 1411) deixam de ser anonimizados como NIF.
- **LLM:** a chave Gemini segue num cabeçalho e não no URL (não aparece em mensagens de erro), e respostas
  bloqueadas ou vazias passam para o *fallback* em vez de dar erro.
- **Fallback local:** cita sempre o documento mais bem classificado, só junta uma segunda frase quando ela tem a ver com a pergunta e já não estraga siglas ("SNS 24" → "sNS 24").
- **Avaliação, app, relatório e notebook:** contagens calculadas a partir dos dados, novo tipo de pergunta `inseguro`,
  latência média, links para a fonte oficial na app, notebook com o import e os caminhos corrigidos.
