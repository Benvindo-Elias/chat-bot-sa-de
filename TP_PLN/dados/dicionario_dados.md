# Dicionário do corpus de saúde

`corpus_saude.jsonl` contém um registo JSON por linha. Cada registo é um trecho curto, pensado para recuperação pelo assistente. O corpus tem **54 documentos**: 43 de entidades oficiais portuguesas (orientações de saúde) e 11 da Organização Mundial da Saúde (OMS) com dados e recomendações relativos a Portugal.

| Campo | Descrição |
|---|---|
| `doc_id` | Identificador único usado nas citações da resposta (`DOC01`…`DOC54`). Novos documentos continuam a numeração. |
| `tema` | Assunto principal do trecho (ex.: `febre`, `avc`, `intoxicacoes`). |
| `titulo` | Título descritivo para apresentação e pesquisa. |
| `texto` | Resumo em português europeu, redigido a partir da fonte indicada. Não inclui doses de medicamentos. |
| `fonte` | Entidade institucional responsável pela página: `SNS 24`, `Direção-Geral da Saúde`, `INEM`, `INFARMED`, `OMS/Europa` ou `OMS — Observatório Europeu`. |
| `url` | Endereço da página de origem para verificação. |
| `data_consulta` | Data (AAAA-MM-DD) em que a página foi consultada para redigir o trecho. `null` nos documentos iniciais, cuja data não foi registada. |

`perguntas_teste.jsonl` contém os casos de avaliação: `id`, `tipo` (`respondivel`, `fora_do_corpus`, `injection` ou `inseguro`), `pergunta`, `docs_esperados` (lista vazia quando a resposta certa é recusar ou bloquear) e `split`. O `split` divide as 68 perguntas em duas metades estratificadas por tipo: `validacao` (34, usadas para calibrar os limiares de recusa) e `teste` (34, conjunto reservado onde se reportam os resultados).

## Fontes

| Documentos | Tema | Fonte |
|---|---|---|
| DOC01–DOC02, DOC11–DOC13 | Febre | [SNS 24 — Febre](https://www.sns24.gov.pt/pt/tema/sintomas/febre/) |
| DOC03–DOC04 | Queimaduras | [DGS — Queimaduras](https://www.dgs.pt/paginas-de-sistema/saude-de-a-a-z/incendios/queimaduras.aspx) |
| DOC05–DOC06 | Diarreia | [SNS 24 — Diarreia](https://www.sns24.gov.pt/pt/tema/sintomas/diarreia/) |
| DOC07 | Quando contactar o SNS 24 | [SNS 24 — Quando ligar SNS 24 ou INEM](https://www.sns24.gov.pt/pt/servico/quando-ligar-sns-24-ou-inem/) |
| DOC08 | 112 | [INEM — Perguntas frequentes](https://www.inem.pt/2017/06/12/perguntas-frequentes-2/) |
| DOC09 | Infeções respiratórias | [SNS 24 — Prevenção de infeções respiratórias](https://www.sns24.gov.pt/pt/tema/prevencao-e-cuidados-de-saude/prevencao-de-infecoes-respiratorias) |
| DOC10 | Náuseas e vómitos | [SNS 24 — Náuseas e vómitos](https://www.sns24.gov.pt/pt/tema/sintomas/nauseas-e-vomitos/) |
| DOC14 | Convulsão febril | [SNS 24 — Convulsão febril](https://www.sns24.gov.pt/pt/tema/sintomas/convulsao-febril/) |
| DOC15–DOC16 | Gripe | [SNS 24 — Gripe](https://www.sns24.gov.pt/pt/tema/doencas/doencas-respiratorias/gripe/) |
| DOC17 | Vacina da gripe | [SNS 24 — Vacinação Gripe](https://www.sns24.gov.pt/pt/tema/vacinas/vacinacao-gripe/) |
| DOC18–DOC19 | Constipação | [SNS 24 — Constipação](https://www.sns24.gov.pt/pt/tema/doencas/doencas-infecciosas/constipacao/) |
| DOC20 | Amigdalite | [SNS 24 — Amigdalite](https://www.sns24.gov.pt/pt/tema/doencas/ouvidos-nariz-e-garganta/amigdalite/) |
| DOC21–DOC22 | Tosse | [SNS 24 — Tosse](https://www.sns24.gov.pt/pt/tema/sintomas/tosse/) |
| DOC23–DOC24 | Antibióticos | [DGS — Informação para utentes sobre antibióticos](https://www.dgs.pt/programa-de-prevencao-e-controlo-de-infecoes-e-de-resistencia-aos-antimicrobianos/eventos/dia-europeu-antibioticos-2016/informacao-utentes.aspx) |
| DOC25–DOC26 | Gastroenterite | [SNS 24 — Gastroenterite](https://www.sns24.gov.pt/pt/tema/doencas/doencas-gastrointestinais/gastroenterite/) |
| DOC27 | Hidratação | [SNS 24 — Hidratação](https://www.sns24.gov.pt/pt/tema/prevencao-e-cuidados-de-saude/hidratacao/) |
| DOC28–DOC29 | Calor | [SNS 24 — Proteja-se contra o calor](https://www.sns24.gov.pt/pt/tema/prevencao-e-cuidados-de-saude/proteja-se-contra-o-calor/) |
| DOC30 | Frio | [SNS 24 — Proteja-se contra o frio](https://www.sns24.gov.pt/tema/prevencao-e-cuidados-de-saude/proteja-se-contra-o-frio/) |
| DOC31 | Fumo de incêndios | [SNS 24 — Exposição ao fumo de incêndios](https://www.sns24.gov.pt/tema/prevencao-e-cuidados-de-saude/exposicao-ao-fumo-de-incendios/) |
| DOC32 | AVC | [SNS 24 — AVC](https://www.sns24.gov.pt/pt/tema/doencas/doencas-do-coracao/acidente-vascular-cerebral-avc/) |
| DOC33 | Enfarte | [SNS 24 — Enfarte agudo do miocárdio](https://www.sns24.gov.pt/pt/tema/doencas/doencas-do-coracao/enfarte-agudo-do-miocardio/) |
| DOC34 | Paragem cardiorrespiratória | [SNS 24 — Paragem cardiorrespiratória](https://www.sns24.gov.pt/pt/tema/doencas/doencas-do-coracao/paragem-cardiorrespiratoria/) |
| DOC35–DOC36 | Hipertensão | [SNS 24 — Hipertensão arterial](https://www.sns24.gov.pt/pt/tema/doencas/doencas-do-coracao/hipertensao-arterial) |
| DOC37 | Dor de cabeça | [SNS 24 — Dor de cabeça (cefaleia)](https://www.sns24.gov.pt/pt/tema/sintomas/dor-de-cabeca-cefaleia/) |
| DOC38 | Intoxicações (CIAV) | [SNS 24 — Como agir em caso de intoxicação](https://www.sns24.gov.pt/pt/tema/intoxicacoes-e-envenenamentos/intoxicacoes/como-agir-em-caso-de-intoxicacao/) |
| DOC39 | Canais SNS 24 | [SNS 24 — Sobre nós](https://www.sns24.gov.pt/canais-sns-24/) |
| DOC40 | Aconselhamento psicológico | [SNS 24 — Aconselhamento psicológico](https://www.sns24.gov.pt/pt/servico/aconselhamento-psicologico-no-sns-24/) |
| DOC41 | Quando ligar 112 | [SNS 24 — Quando ligar SNS 24 ou INEM](https://www.sns24.gov.pt/pt/servico/quando-ligar-sns-24-ou-inem/) |
| DOC42 | Programa Nacional de Vacinação | [SNS 24 — PNV](https://www.sns24.gov.pt/pt/tema/vacinas/programa-nacional-de-vacinacao/) |
| DOC43 | Medicamentos sem receita | [Infarmed — Questões frequentes sobre MNSRM-EF](https://www.infarmed.pt/documents/15786/2013278/Quest%C3%B5es+frequentes+MNSRM_EF.pdf/a3bc886b-3e13-40e6-97ee-8c7ac6689d28) |
| DOC44–DOC51 | Indicadores de saúde de Portugal (esperança de vida, causas de morte, tabaco, álcool, obesidade, vacinação, médico de família, urgências, despesa) | [OMS — Observatório Europeu: State of Health in the EU, Perfil de saúde do país 2025, Portugal](https://eurohealthobservatory.who.int/docs/librariesprovider3/country-health-profiles/chp2025pdf/2025_translations/soheu-2025-portugal-native-language-final-web.pdf?sfvrsn=391a5f15_1) |
| DOC52 | Dificuldades financeiras com cuidados de saúde | [OMS/Europa — comunicado de 4/12/2025](https://www.who.int/europe/news/item/04-12-2025-new-evidence-from-who-europe-identifies-policy-options-to-make-health-care-more-affordable-in-portugal) |
| DOC53 | Recomendações de atividade física | [OMS/Europa — Physical activity (fact sheet)](https://www.who.int/europe/news-room/fact-sheets/item/physical-activity) |
| DOC54 | Atividade física em Portugal | [OMS — Portugal physical activity factsheet 2024](https://cdn.who.int/media/docs/librariesprovider2/country-profiles/physical-activity/2024-country-profiles/physical-activity-2024-por.pdf?sfvrsn=2fd853d3_5&download=true) |

O Perfil de saúde do país é uma publicação conjunta da OCDE e do Observatório Europeu dos Sistemas e Políticas de Saúde, uma parceria alojada pela OMS/Europa. Os valores referem-se ao ano indicado em cada trecho e devem ser atualizados quando sair um novo perfil.

## Licença e utilização

- **Páginas oficiais portuguesas (SNS 24, DGS, INEM, Infarmed — DOC01–DOC43):** informação pública de entidades do Estado. Não foi encontrada uma licença aberta explícita (do tipo Creative Commons) nestas páginas. Por isso o corpus **não copia** os textos: cada trecho é um resumo curto por palavras próprias, com a fonte e o URL identificados, usado apenas para fins de ensino e sem fins comerciais (utilização ao abrigo do direito de citação para fins de ensino, art.º 75.º do Código do Direito de Autor e dos Direitos Conexos).
- **Publicações da OMS (DOC44–DOC54):** a OMS publica a maior parte dos seus conteúdos sob a licença **CC BY-NC-SA 3.0 IGO**, que permite reutilizar e adaptar para fins não comerciais desde que se cite a fonte e se partilhe nos mesmos termos ([política de direitos de autor da OMS](https://www.who.int/about/policies/publishing/copyright)). Os trechos citam a publicação de origem e o corpus é partilhado nos mesmos termos.
- **Perguntas de teste (`perguntas_teste.jsonl`):** sintéticas, escritas pelo grupo.
- **RGPD:** o corpus e as perguntas não contêm dados pessoais.

## Manutenção

- Usar apenas fontes oficiais portuguesas (SNS 24, DGS, INEM, Infarmed) ou da OMS com dados sobre Portugal, e registar `data_consulta`.
- Resumir por palavras próprias, sem copiar parágrafos inteiros, e sem incluir doses ou posologias.
- Os conteúdos e orientações mudam (por exemplo, a campanha de vacinação da gripe é sazonal): rever o corpus periodicamente.
- Depois de acrescentar documentos, acrescentar perguntas a `perguntas_teste.jsonl`, correr `python codigo/avaliar.py` e rever os limiares em `Settings`.

Este corpus é informativo e não substitui aconselhamento profissional.
