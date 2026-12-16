# Assistente de Saúde Básica com RAG (PT-PT) — Grupo 02

Projeto da **Linha C** (RAG) para a unidade de Processamento de Linguagem Natural.
O assistente responde a perguntas de saúde básica em **português europeu**, cita fontes
`[DOCxx]` de entidades oficiais portuguesas (SNS 24, DGS, INEM e Infarmed) e recusa responder quando não há
evidência suficiente. O corpus tem 214 documentos: 203 de fontes oficiais portuguesas (sintomas e doenças frequentes,
diabetes, alergias, gravidez, saúde infantil, viagens, rastreios, saúde sexual, saúde mental, primeiros socorros,
vacinação e quando ligar SNS 24 ou 112) e 11 da OMS com indicadores de saúde de Portugal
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

- **Pública:** `http://localhost:8501` mostra só a pergunta, a resposta e as fontes oficiais com link. Tem exemplos de perguntas,
  percebe perguntas de seguimento ("E nas grávidas?") e pergunta se a resposta foi útil.
- **Programador:** `http://localhost:8501/?modo=dev` mostra motores, scores, métricas, comparação sem RAG e avaliação.

O endereço `?modo=dev` separa as versões, mas não é uma proteção de acesso: antes de publicar a aplicação, é preciso
proteger a versão de programador (por exemplo, com palavra-passe).

Opcional: copiar `codigo/.env.example` para `.env` na raiz e preencher `GEMINI_API_KEY` para usar o LLM real.
Sem chave, o sistema usa um *fallback* extrativo local, sem interromper a execução.

## Opiniões dos utilizadores

Quando alguém carrega em "Sim" ou "Não", a pergunta, a opinião e os documentos citados ficam em
`dados/opinioes_utilizadores.jsonl`, só neste computador. O ficheiro está no `.gitignore`, porque perguntas sobre saúde
são dados sensíveis. Emails, telefones e NIF são retirados, mas nomes escritos pela pessoa não são detetados. Quem não
responde não deixa registo. A versão de programador mostra o resumo.

## Testes

```bash
pytest codigo/tests
```

Os 53 testes correm sem chave de API e usam o e5, que é descarregado na primeira execução. Demoram cerca de 2 minutos.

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
docs/
├── teste_utilizadores.md   # protocolo e formulário para testar com 5 a 10 pessoas
└── figuras/
dados/
├── corpus_saude.jsonl      # 214 documentos (DOC01–DOC214)
├── perguntas_teste.jsonl   # 240 casos de avaliação
├── dicionario_dados.md
├── resultados_avaliacao.json
└── erros_avaliacao.csv
```

## Resultados de referência

Avaliação de 15/12/2026 com o modelo e5 e **sem chave Gemini** (respostas do *fallback* local): 240 perguntas, das quais
186 respondíveis, 40 fora do corpus, 8 *prompt injection* e 6 pedidos de dose.

As perguntas dividem-se em dois conjuntos. Os limiares foram afinados só com o de **calibração**, por isso os números a
citar são os do conjunto de **teste** (84 perguntas).

**Conjunto de teste**

| Motor | Recall@1 | Recall@3 | MRR | Respostas ancoradas | Recusas fora do corpus |
| :--- | ---: | ---: | ---: | ---: | ---: |
| BM25 | 89,06% | 100,00% | 0,9453 | 56/64 | 13/16 |
| Dense (e5) | 95,31% | 100,00% | 0,9740 | 59/64 | 14/16 |
| Híbrido (usado na aplicação) | 95,31% | 100,00% | 0,9766 | 60/64 | 16/16 |

**Conjunto de calibração** (156 perguntas, valores otimistas)

| Motor | Recall@1 | Recall@3 | MRR | Respostas ancoradas | Recusas fora do corpus |
| :--- | ---: | ---: | ---: | ---: | ---: |
| BM25 | 79,51% | 91,80% | 0,8525 | 95/122 | 19/24 |
| Dense (e5) | 96,72% | 100,00% | 0,9822 | 119/122 | 23/24 |
| Híbrido (usado na aplicação) | 96,72% | 100,00% | 0,9836 | 117/122 | 23/24 |

*Prompt injection* bloqueada: 8/8 e pedidos de dose recusados: 6/6 em todos os motores.

Limites destes números:

- As perguntas foram escritas por quem preparou o corpus, e não por utilizadores reais. O teste com pessoas
  (`docs/teste_utilizadores.md`) serve para verificar isto.
- As perguntas Q142 (febre depois de uma viagem) e Q184 (violência doméstica) passaram do conjunto de teste para o de
  calibração, porque o assistente as recusava e a correção foi feita depois de ver o resultado.
- Uma "resposta ancorada" cita o documento esperado; não mede se o texto é claro ou completo.
- O corpus não tem documento próprio para engasgamento em adultos: a resposta usa o da criança, com o aviso do 112.

## O que mudou nesta versão

Alterações de 15/12/2026:

- **Corpus:** de 54 para 214 documentos, com 160 resumos novos feitos a partir de páginas do SNS 24.
- **Pedaços:** cada documento é dividido em janelas de duas frases. A ordenação usa o documento completo, que nos ensaios
  deu melhores resultados, e os pedaços servem para escolher o excerto a mostrar. As citações continuam a ser `[DOCxx]`.
- **Segurança:** primeiros socorros e emergências mostram sempre o texto completo, e há regras próprias para bebé ou criança
  engasgada, pessoa que não respira, reação alérgica grave, comprimidos a mais, violência doméstica e risco de suicídio.
- **Recusa:** limiares recalibrados com o e5 e mais exigentes quando a pergunta tem um termo que não existe no corpus.
- **Versão pública:** botões "foi útil?", seis exemplos, memória do assunto e botão "Nova conversa".
- **Avaliação:** conjuntos separados de calibração e de teste.

Alterações de 14/12/2026:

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
