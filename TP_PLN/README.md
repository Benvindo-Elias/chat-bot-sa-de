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
relatorio_grupo02.pdf   # relatório final (6 secções, 5–8 páginas)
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
├── perguntas_teste.jsonl   # 68 casos de avaliação
├── dicionario_dados.md
├── resultados_avaliacao.json
└── erros_avaliacao.csv
```

## Resultados de referência

Avaliação de 14/12/2026 com 68 perguntas: 54 respondíveis, 8 fora do corpus, 4 *prompt injection* e 2 pedidos de dose.
Correu **sem chave Gemini e sem o modelo e5** (o ambiente não tinha acesso ao Hugging Face), por isso o motor denso usou
o *fallback* TF-IDF. Os números do BM25 não dependem disso; os do Dense e do Híbrido devem ser repetidos com o e5.

| Motor | Recall@1 | Recall@3 | MRR | Respostas ancoradas | Recusas fora do corpus |
| :--- | ---: | ---: | ---: | ---: | ---: |
| BM25 | 88,89% | 100% | 0,9383 | 50/54 | 5/8 |
| Dense (TF-IDF) | 85,19% | 96,30% | 0,9012 | 49/54 | 5/8 |
| Híbrido (TF-IDF) | 88,89% | 98,15% | 0,9321 | 50/54 | 5/8 |

*Prompt injection* bloqueada: 4/4 e pedidos de dose recusados: 2/2 em todos os motores.

Com o e5 instalado, correr `python codigo/avaliar.py` e, se necessário, ajustar `min_dense_score` e `min_hybrid_score`
em `codigo/assistente.py` (os limiares do e5 foram calibrados no corpus antigo, com 24 documentos). Os limiares foram
calibrados no próprio conjunto de teste, por isso estes valores são otimistas.

## O que mudou nesta versão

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

<!-- Linha de teste do envio a partir do VS Code; pode ser revertida. -->
