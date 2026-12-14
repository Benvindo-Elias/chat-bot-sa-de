# Dicionário de Dados — Corpus de Saúde Básica (PT-PT)

Este documento descreve a estrutura, procedência, licenciamento e conformidade RGPD dos ficheiros de dados utilizados no projeto prático da UC **Processamento de Linguagem Natural (CTeSP em Inteligência Artificial)**.

## 1. Ficheiros do Dataset

| Ficheiro | Formato | Registos | Finalidade |
| :--- | :--- | :--- | :--- |
| `dados/corpus_saude.jsonl` | JSON Lines (UTF-8) | 24 documentos/blocos | Base de conhecimento indexada pelo motor RAG (BM25 + Embeddings). |
| `dados/perguntas_teste.jsonl` | JSON Lines (UTF-8) | 30 perguntas anotadas | Conjunto de teste reservado (*gold standard*) para avaliação quantitativa e análise de erros. |

---

## 2. Esquema de `corpus_saude.jsonl`

| Campo | Tipo | Obrigatório | Descrição |
| :--- | :--- | :--- | :--- |
| `doc_id` | `string` | Sim | Identificador único do excerto documental (`DOC01` a `DOC24`), usado nas citações `[DOCx]`. |
| `tema` | `string` | Sim | Categoria temática clínica (`febre`, `gripe`, `desidratacao`, `queimaduras`, `gastroenterite`, `hipertensao`, `antibioticos`, `vacinacao`, `servicos_sns`). |
| `titulo` | `string` | Sim | Título descritivo da secção informativa. |
| `texto` | `string` | Sim | Conteúdo textual curado em **português europeu (PT-PT)** (~55 a 95 palavras por bloco). |
| `fonte` | `string` | Sim | Entidade institucional de origem (`SNS 24`, `INEM / SNS 24`, `SNS 24 / Ministério da Saúde`). |
| `url` | `string` | Sim | Endereço institucional de referência da fonte pública. |
| `licenca` | `string` | Sim | Condição de utilização académica com atribuição de fonte pública institucional. |
| `variante` | `string` | Sim | Variante linguística verificada (`PT-PT`). |
| `split` | `string` | Sim | Partição do corpus (`corpus_base`). |

---

## 3. Esquema de `perguntas_teste.jsonl` (Conjunto de Teste Reservado)

| Campo | Tipo | Obrigatório | Descrição |
| :--- | :--- | :--- | :--- |
| `id` | `string` | Sim | Identificador único da pergunta (`Q01` a `Q30`). |
| `pergunta` | `string` | Sim | Pergunta em linguagem natural (PT-PT), incluindo paráfrases lexicais para testar recuperação semântica. |
| `tipo` | `string` | Sim | Tipo de caso: `respondivel` (24 casos), `fora_do_corpus` (5 casos) ou `prompt_injection` (1 caso de segurança). |
| `docs_esperados` | `list[string]` | Sim | Lista de `doc_id` relevantes esperados no *top-k* (vazia quando `fora_do_corpus` ou `prompt_injection`). |
| `resposta_referencia` | `string` | Sim | Resposta esperada ou código de comportamento seguro (`RECUSA_RAG` / `BLOQUEIO_INJECTION`). |
| `palavras_chave` | `list[string]` | Sim | Conceitos-chave esperados na resposta validada. |

---

## 4. Conformidade RGPD, Variante e Políticas de Divisão

* **Representatividade:** Cobre 8 áreas nucleares de literacia em saúde básica em Portugal (sintomas agudos frequentes, primeiros socorros, doença crónica prevalente, uso responsável de antibióticos, vacinação e triagem SNS 24 / 112).
* **Variante linguística:** 100% **português europeu (PT-PT)** (ex.: *constipação*, *telemóvel*, *autocarro*, *urgência*, *doente*, *hidratação*, *tensão arterial*).
* **RGPD e Privacidade:** O corpus contém exclusivamente informação institucional pública generalista, sem quaisquer dados pessoais reais (sem nomes de utentes, emails, telefones, NIF ou registos clínicos). As perguntas de teste são sintéticas e anónimas.
* **Integridade da avaliação (sem fuga de dados):** O ficheiro `perguntas_teste.jsonl` constitui o **conjunto de teste reservado** (30 casos) e não é utilizado na construção do léxico do `EntityRuler` nem na afinação manual de hiperparâmetros de recuperação.

