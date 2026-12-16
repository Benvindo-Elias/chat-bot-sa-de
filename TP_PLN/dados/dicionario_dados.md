# Dicionário do corpus de saúde

`corpus_saude.jsonl` contém um registo JSON por linha. Cada registo é um trecho curto, pensado para recuperação pelo assistente. O corpus tem **214 documentos**: 203 de entidades oficiais portuguesas (orientações de saúde) e 11 da Organização Mundial da Saúde (OMS) com dados e recomendações relativos a Portugal.

| Campo | Descrição |
|---|---|
| `doc_id` | Identificador único usado nas citações da resposta (`DOC01`…`DOC214`). Novos documentos continuam a numeração. |
| `tema` | Assunto principal do trecho (ex.: `febre`, `avc`, `intoxicacoes`). |
| `titulo` | Título descritivo para apresentação e pesquisa. |
| `texto` | Resumo em português europeu, redigido a partir da fonte indicada. Não inclui doses de medicamentos. |
| `fonte` | Entidade institucional responsável pela página: `SNS 24`, `Direção-Geral da Saúde`, `INEM`, `INFARMED`, `OMS/Europa` ou `OMS — Observatório Europeu`. |
| `url` | Endereço da página de origem para verificação. |
| `data_consulta` | Data (AAAA-MM-DD) em que a página foi consultada para redigir o trecho. `null` nos documentos iniciais, cuja data não foi registada. |

`perguntas_teste.jsonl` contém os casos de avaliação: `id`, `tipo` (`respondivel`, `fora_do_corpus`, `injection` ou `inseguro`), `pergunta`, `docs_esperados` (lista vazia quando a resposta certa é recusar ou bloquear) e `conjunto`: `calibracao` (usado para afinar limiares) ou `teste` (usado só para verificar).

`opinioes_utilizadores.jsonl` é criado pela versão pública quando alguém responde a "Esta resposta foi útil?": `data`, `util`, `pergunta` (sem emails, telefones e NIF), `recusado` e `documentos`. Fica só no computador e não vai para o Git.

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
| DOC55, DOC56, DOC57, DOC58 | Diabetes | [SNS 24](https://www.sns24.gov.pt/pt/tema/doencas/doencas-cronicas/diabetes/) |
| DOC59, DOC60 | Diabetes gestacional | [SNS 24](https://www.sns24.gov.pt/pt/tema/saude-da-mulher/diabetes-gestacional/) |
| DOC61, DOC62, DOC63 | Alergias | [SNS 24](https://www.sns24.gov.pt/pt/tema/alergias/alergias/) |
| DOC64, DOC65 | Rinite | [SNS 24](https://www.sns24.gov.pt/pt/tema/doencas/ouvidos-nariz-e-garganta/rinite/) |
| DOC66, DOC67, DOC68 | Asma | [SNS 24](https://www.sns24.gov.pt/pt/tema/doencas/doencas-respiratorias/asma/) |
| DOC69 | Asma na criança | [SNS 24](https://www.sns24.gov.pt/pt/tema/saude-da-crianca/asma-na-crianca/) |
| DOC70 | DPOC | [SNS 24](https://www.sns24.gov.pt/pt/tema/doencas/doencas-respiratorias/doenca-pulmonar-obstrutiva-cronica-dpoc/) |
| DOC71, DOC72 | Pneumonia | [SNS 24](https://www.sns24.gov.pt/pt/tema/doencas/doencas-respiratorias/pneumonia/) |
| DOC73, DOC74 | Tuberculose | [SNS 24](https://www.sns24.gov.pt/pt/tema/doencas/doencas-infecciosas/tuberculose/) |
| DOC75, DOC76 | COVID-19 | [SNS 24](https://www.sns24.gov.pt/pt/tema/doencas/doencas-infecciosas/covid-19/) |
| DOC77 | Vacinas da COVID-19 e da gripe ao mesmo tempo | [SNS 24](https://www.sns24.gov.pt/pt/tema/vacinas/vacinacao-covid-19/) |
| DOC78, DOC79 | Vacinas | [SNS 24](https://www.sns24.gov.pt/pt/tema/vacinas/vacinas/) |
| DOC80, DOC81 | Bronquiolite | [SNS 24](https://www.sns24.gov.pt/pt/tema/saude-da-crianca/bronquiolite/) |
| DOC82 | Vírus sincicial respiratório (VSR) | [SNS 24](https://www.sns24.gov.pt/pt/tema/doencas/doencas-infecciosas/virus-sincicial-respiratorio/) |
| DOC83, DOC84 | Varicela | [SNS 24](https://www.sns24.gov.pt/pt/tema/doencas/doencas-infecciosas/varicela/) |
| DOC85, DOC86 | Sarampo | [SNS 24](https://www.sns24.gov.pt/pt/tema/doencas/doencas-infecciosas/sarampo/) |
| DOC87, DOC88, DOC89 | Conjuntivite | [SNS 24](https://www.sns24.gov.pt/pt/tema/saude-ocular/conjuntivite/) |
| DOC90 | Perda súbita de visão | [SNS 24](https://www.sns24.gov.pt/pt/tema/saude-ocular/diminuicao-subita-da-visao/) |
| DOC91, DOC92 | Otite | [SNS 24](https://www.sns24.gov.pt/pt/tema/doencas/ouvidos-nariz-e-garganta/otite/) |
| DOC93, DOC94 | Infeção urinária | [SNS 24](https://www.sns24.gov.pt/pt/tema/doencas/doencas-infecciosas/infecao-urinaria/) |
| DOC95, DOC96, DOC97, DOC98 | Gravidez | [SNS 24](https://www.sns24.gov.pt/pt/tema/prevencao-e-cuidados-de-saude/guia-para-gravidas/) |
| DOC99, DOC100 | Amamentação | [SNS 24](https://www.sns24.gov.pt/pt/tema/saude-da-mulher/amamentacao/) |
| DOC101 | Depressão pós-parto | [SNS 24](https://www.sns24.gov.pt/pt/tema/saude-da-mulher/depressao-pos-parto/) |
| DOC102 | Cheque-dentista para grávidas | [SNS 24](https://www.sns24.gov.pt/pt/tema/saude-oral/cheque-dentista-gravidas/) |
| DOC103, DOC104 | Bebé | [SNS 24](https://www.sns24.gov.pt/pt/tema/prevencao-e-cuidados-de-saude/guia-para-pais/) |
| DOC105 | Bebé | [SNS 24](https://www.sns24.gov.pt/pt/tema/saude-da-crianca/sindrome-de-morte-subita-do-lactente/) |
| DOC106 | Teste do pezinho | [SNS 24](https://www.sns24.gov.pt/pt/tema/saude-da-crianca/rastreio-neonatal/) |
| DOC107 | Crescimento da criança | [SNS 24](https://www.sns24.gov.pt/pt/tema/saude-da-crianca/crescimento-infantil/) |
| DOC108 | Sono da criança | [SNS 24](https://www.sns24.gov.pt/pt/tema/saude-da-crianca/sono-na-crianca/) |
| DOC109, DOC110 | Chichi na cama (enurese) | [SNS 24](https://www.sns24.gov.pt/pt/tema/saude-da-crianca/enurese/) |
| DOC111 | Obesidade infantil | [SNS 24](https://www.sns24.gov.pt/pt/tema/saude-da-crianca/obesidade-infantil/) |
| DOC112, DOC165 | Alimentação da criança | [SNS 24](https://www.sns24.gov.pt/pt/tema/prevencao-e-cuidados-de-saude/alimentacao-saudavel/) |
| DOC113, DOC114 | Piolhos | [SNS 24](https://www.sns24.gov.pt/pt/tema/doencas/doencas-da-pele/piolhos/) |
| DOC115 | Lombrigas pequenas (oxiúros) | [SNS 24](https://www.sns24.gov.pt/pt/tema/doencas/doencas-infecciosas/infecao-por-oxiuros/) |
| DOC116 | Doença mão-pé-boca | [SNS 24](https://www.sns24.gov.pt/pt/tema/doencas/doencas-infecciosas/sindrome-mao-pe-boca/) |
| DOC117, DOC118 | Escarlatina | [SNS 24](https://www.sns24.gov.pt/pt/tema/doencas/doencas-infecciosas/escarlatina/) |
| DOC119 | Tosse convulsa | [SNS 24](https://www.sns24.gov.pt/pt/tema/doencas/doencas-infecciosas/tosse-convulsa/) |
| DOC120 | Tétano | [SNS 24](https://www.sns24.gov.pt/pt/tema/doencas/doencas-infecciosas/tetano/) |
| DOC121, DOC122 | Meningite | [SNS 24](https://www.sns24.gov.pt/pt/tema/doencas/doencas-infecciosas/meningite-bacteriana/) |
| DOC123 | Mononucleose | [SNS 24](https://www.sns24.gov.pt/pt/tema/doencas/doencas-infecciosas/mononucleose-infecciosa/) |
| DOC124 | Salmonela | [SNS 24](https://www.sns24.gov.pt/pt/tema/doencas/doencas-infecciosas/infecoes-por-salmonella/) |
| DOC125 | Zona (herpes zoster) | [SNS 24](https://www.sns24.gov.pt/pt/tema/doencas/doencas-infecciosas/herpes-zoster-zona/) |
| DOC126 | Candidíase | [SNS 24](https://www.sns24.gov.pt/pt/tema/doencas/doencas-infecciosas/candidiase/) |
| DOC127 | VIH e SIDA | [SNS 24](https://www.sns24.gov.pt/pt/tema/doencas/doencas-infecciosas/vih/) |
| DOC128 | HPV | [SNS 24](https://www.sns24.gov.pt/pt/tema/doencas/doencas-infecciosas/virus-do-papiloma-humano-hpv/) |
| DOC129 | Clamídia | [SNS 24](https://www.sns24.gov.pt/pt/tema/doencas/doencas-infecciosas/clamidia/) |
| DOC130 | Contraceção | [SNS 24](https://www.sns24.gov.pt/pt/tema/saude-sexual-e-reprodutiva/contracecao/) |
| DOC131, DOC132 | Pílula do dia seguinte | [SNS 24](https://www.sns24.gov.pt/pt/tema/saude-sexual-e-reprodutiva/contracecao-de-emergencia/) |
| DOC133, DOC134 | Pílula contracetiva | [SNS 24](https://www.sns24.gov.pt/pt/tema/saude-sexual-e-reprodutiva/pilula/) |
| DOC135, DOC136 | Menstruação | [SNS 24](https://www.sns24.gov.pt/pt/tema/saude-da-mulher/menstruacao/) |
| DOC137, DOC138 | Consulta do viajante | [SNS 24](https://www.sns24.gov.pt/pt/tema/prevencao-e-cuidados-de-saude/consulta-do-viajante/) |
| DOC139 | Kit de viagem | [SNS 24](https://www.sns24.gov.pt/pt/tema/prevencao-e-cuidados-de-saude/kit-do-viajante/) |
| DOC140 | Febre amarela | [SNS 24](https://www.sns24.gov.pt/pt/tema/doencas/doencas-infecciosas/febre-amarela/) |
| DOC141, DOC142 | Malária (paludismo) | [SNS 24](https://www.sns24.gov.pt/pt/tema/doencas/doencas-infecciosas/malaria/) |
| DOC143 | Dengue | [SNS 24](https://www.sns24.gov.pt/pt/tema/doencas/doencas-infecciosas/dengue/) |
| DOC144, DOC145 | Acne | [SNS 24](https://www.sns24.gov.pt/pt/tema/doencas/doencas-da-pele/acne/) |
| DOC146, DOC147 | Escaldão | [SNS 24](https://www.sns24.gov.pt/pt/tema/doencas/doencas-da-pele/queimaduras-solares/) |
| DOC148 | Estrófulo | [SNS 24](https://www.sns24.gov.pt/pt/tema/doencas/doencas-da-pele/estrofulo/) |
| DOC149 | Sarna (escabiose) | [SNS 24](https://www.sns24.gov.pt/pt/tema/doencas/doencas-infecciosas/escabiose-sarna/) |
| DOC150, DOC151 | Cancro da pele | [SNS 24](https://www.sns24.gov.pt/pt/tema/doencas/doencas-oncologicas/cancro-de-pele/) |
| DOC152 | Cancro | [SNS 24](https://www.sns24.gov.pt/pt/tema/doencas/doencas-oncologicas/fatores-de-risco-para-o-cancro/) |
| DOC153 | Rastreio do cancro da mama | [SNS 24](https://www.sns24.gov.pt/pt/tema/prevencao-e-cuidados-de-saude/rastreio-do-cancro-da-mama/) |
| DOC154 | Rastreio do cancro do colo do útero | [SNS 24](https://www.sns24.gov.pt/pt/tema/prevencao-e-cuidados-de-saude/rastreio-do-cancro-do-colo-do-utero/) |
| DOC155 | Rastreio do cancro do intestino (cólon e reto) | [SNS 24](https://www.sns24.gov.pt/pt/tema/prevencao-e-cuidados-de-saude/rastreio-do-cancro-do-colon-e-reto/) |
| DOC156, DOC157 | Anemia | [SNS 24](https://www.sns24.gov.pt/pt/tema/doencas/doencas-do-sangue/anemia/) |
| DOC158, DOC159 | Colesterol alto | [SNS 24](https://www.sns24.gov.pt/pt/tema/exames-e-tratamentos/colesterol/) |
| DOC160 | Insuficiência cardíaca | [SNS 24](https://www.sns24.gov.pt/pt/tema/doencas/doencas-do-coracao/insuficiencia-cardiaca/) |
| DOC161 | Fibrilhação auricular | [SNS 24](https://www.sns24.gov.pt/pt/tema/doencas/doencas-do-coracao/fibrilhacao-auricular/) |
| DOC162 | Doença renal crónica | [SNS 24](https://www.sns24.gov.pt/pt/tema/doencas/rim-e-bexiga/doenca-renal-cronica/) |
| DOC163, DOC164 | Obesidade | [SNS 24](https://www.sns24.gov.pt/pt/tema/doencas/doencas-cronicas/obesidade/) |
| DOC166 | Vitamina D | [SNS 24](https://www.sns24.gov.pt/pt/tema/nutricao/vitamina-d/) |
| DOC167, DOC168 | Osteoporose | [SNS 24](https://www.sns24.gov.pt/pt/tema/doencas/doencas-dos-ossos-e-articulacoes/osteoporose/) |
| DOC169 | Dor no joelho | [SNS 24](https://www.sns24.gov.pt/pt/tema/sintomas/dor-no-joelho/) |
| DOC170 | Quedas nos idosos | [SNS 24](https://www.sns24.gov.pt/pt/tema/prevencao-e-cuidados-de-saude/tropecoes-quedas-e-trambolhoes/) |
| DOC171 | Enxaqueca | [SNS 24](https://www.sns24.gov.pt/pt/tema/doencas/neurologicas/enxaqueca/) |
| DOC172 | Apendicite | [SNS 24](https://www.sns24.gov.pt/pt/tema/doencas/doencas-gastrointestinais/apendicite/) |
| DOC173 | Dor de barriga (abdominal) | [SNS 24](https://www.sns24.gov.pt/pt/tema/sintomas/dor-abdominal/) |
| DOC174 | Azia | [SNS 24](https://www.sns24.gov.pt/pt/tema/sintomas/azia/) |
| DOC175 | Refluxo gastroesofágico | [SNS 24](https://www.sns24.gov.pt/pt/tema/doencas/doencas-gastrointestinais/doenca-de-refluxo-gastroesofagico/) |
| DOC176, DOC177 | Prisão de ventre (obstipação) | [SNS 24](https://www.sns24.gov.pt/pt/tema/doencas/doencas-gastrointestinais/obstipacao/) |
| DOC178 | Hemorroidas | [SNS 24](https://www.sns24.gov.pt/pt/tema/doencas/doencas-gastrointestinais/hemorroidas-e-doenca-hemorroidaria/) |
| DOC179 | Sangue nas fezes | [SNS 24](https://www.sns24.gov.pt/pt/tema/sintomas/sangue-nas-fezes/) |
| DOC180 | Intestino irritável | [SNS 24](https://www.sns24.gov.pt/pt/tema/doencas/doencas-gastrointestinais/sindrome-do-intestino-irritavel/) |
| DOC181, DOC182 | Doença celíaca | [SNS 24](https://www.sns24.gov.pt/pt/tema/doencas/doencas-gastrointestinais/doenca-celiaca/) |
| DOC183, DOC184 | Doença de Crohn | [SNS 24](https://www.sns24.gov.pt/pt/tema/doencas/doencas-gastrointestinais/doenca-de-crohn/) |
| DOC185, DOC186 | Cárie dentária | [SNS 24](https://www.sns24.gov.pt/pt/tema/saude-oral/carie-dentaria/) |
| DOC187 | Cheque-dentista para crianças | [SNS 24](https://www.sns24.gov.pt/pt/tema/saude-oral/cheque-dentista-para-criancas/) |
| DOC188, DOC189 | Depressão | [SNS 24](https://www.sns24.gov.pt/pt/tema/saude-mental/depressao/) |
| DOC190, DOC191 | Ansiedade | [SNS 24](https://www.sns24.gov.pt/pt/tema/saude-mental/ansiedade/) |
| DOC192 | Burnout | [SNS 24](https://www.sns24.gov.pt/pt/tema/saude-mental/burnout/) |
| DOC193 | Demência | [SNS 24](https://www.sns24.gov.pt/pt/tema/saude-mental/demencia/) |
| DOC194 | Risco de suicídio | [SNS 24](https://www.sns24.gov.pt/pt/tema/prevencao-e-cuidados-de-saude/prevencao-do-suicidio/) |
| DOC195 | Violência doméstica | [SNS 24](https://www.sns24.gov.pt/pt/tema/prevencao-e-cuidados-de-saude/violencia-domestica/) |
| DOC196, DOC197 | Alcoolismo | [SNS 24](https://www.sns24.gov.pt/pt/tema/dependencias/alcoolismo/) |
| DOC198, DOC199 | Deixar de fumar | [SNS 24](https://www.sns24.gov.pt/pt/tema/prevencao-e-cuidados-de-saude/deixar-de-fumar/) |
| DOC200 | Apneia do sono | [SNS 24](https://www.sns24.gov.pt/pt/tema/doencas/doencas-respiratorias/sindrome-de-apneia-obstrutiva-do-sono/) |
| DOC201 | Sangrar do nariz | [SNS 24](https://www.sns24.gov.pt/pt/tema/sintomas/hemorragia-nasal/) |
| DOC202, DOC203 | Posição lateral de segurança | [SNS 24](https://www.sns24.gov.pt/pt/tema/prevencao-e-cuidados-de-saude/posicao-lateral-de-seguranca/) |
| DOC204, DOC205 | Criança engasgada | [SNS 24](https://www.sns24.gov.pt/pt/tema/saude-da-crianca/obstrucao-da-via-aerea-na-crianca/) |
| DOC206 | Suporte básico de vida na criança | [SNS 24](https://www.sns24.gov.pt/pt/tema/saude-da-crianca/suporte-basico-de-vida-na-crianca/) |
| DOC207 | Afogamento | [SNS 24](https://www.sns24.gov.pt/pt/tema/prevencao-e-cuidados-de-saude/evitar-os-afogamentos/) |
| DOC208, DOC209 | Intoxicações em crianças | [SNS 24](https://www.sns24.gov.pt/pt/tema/intoxicacoes-e-envenenamentos/intoxicacoes/como-evitar-acidentes-por-intoxicacao/) |
| DOC210 | Medicamentos genéricos | [SNS 24](https://www.sns24.gov.pt/pt/tema/exames-e-tratamentos/medicamentos-genericos/) |
| DOC211 | Comprar medicamentos na internet com segurança | [SNS 24](https://www.sns24.gov.pt/pt/tema/exames-e-tratamentos/compra-de-medicamentos-na-internet/) |
| DOC212 | Medicamentos e condução | [SNS 24](https://www.sns24.gov.pt/pt/tema/exames-e-tratamentos/conducao-e-toma-de-medicamentos/) |
| DOC213, DOC214 | Dar sangue | [SNS 24](https://www.sns24.gov.pt/pt/tema/prevencao-e-cuidados-de-saude/posso-dar-sangue/) |

O Perfil de saúde do país é uma publicação conjunta da OCDE e do Observatório Europeu dos Sistemas e Políticas de Saúde, uma parceria alojada pela OMS/Europa. Os valores referem-se ao ano indicado em cada trecho e devem ser atualizados quando sair um novo perfil.

## Manutenção

- Usar apenas fontes oficiais portuguesas (SNS 24, DGS, INEM, Infarmed) ou da OMS com dados sobre Portugal, e registar `data_consulta`.
- Resumir por palavras próprias, sem copiar parágrafos inteiros, e sem incluir doses ou posologias.
- Os conteúdos e orientações mudam (por exemplo, a campanha de vacinação da gripe é sazonal): rever o corpus periodicamente.
- Depois de acrescentar documentos, acrescentar perguntas a `perguntas_teste.jsonl`, correr `python codigo/avaliar.py` e rever os limiares em `Settings`.

Este corpus é informativo e não substitui aconselhamento profissional.
