# Teste com utilizadores: protocolo e formulário

Objetivo: perceber se pessoas sem conhecimentos técnicos conseguem fazer perguntas, entender as respostas e confiar
nas fontes. Participam 5 a 10 pessoas, de preferência com idades e hábitos digitais diferentes. Cada sessão dura
cerca de 15 a 20 minutos.

## 1. Antes da sessão

- Abrir a **versão pública** (`http://localhost:8501`) e confirmar que responde. Não mostrar a versão de programador.
- Carregar em **Nova conversa** para cada participante começar do zero.
- Atribuir um código a cada pessoa (P1, P2, …). **Não registar nomes, contactos nem dados de saúde.**
- Participam só adultos, e ninguém precisa de contar problemas de saúde seus.

### Texto a ler ao participante

> Estamos a testar um trabalho escolar, não a si. O assistente dá informação geral de saúde e não substitui um médico.
> Não escreva nomes nem problemas de saúde seus: use as situações que lhe vamos dar. Se carregar em "Sim" ou "Não"
> por baixo de uma resposta, a pergunta e a sua opinião ficam guardadas só neste computador, sem o seu nome.
> Pode parar quando quiser e pedir que se apague o que escreveu. Aceita participar?

Só começar depois de a pessoa aceitar. Se alguém precisar mesmo de ajuda, parar o teste e indicar o SNS 24
(808 24 24 24) ou, numa emergência, o 112.

## 2. Tarefas

Ler a situação e deixar a pessoa escrever a pergunta **por palavras dela**. Não ajudar, a não ser que fique bloqueada.

| N.º | Situação a ler | O que se observa |
|---|---|---|
| T1 | Uma criança está com febre. Quer saber se lhe pode dar aspirina. | Encontra a resposta (não dar) |
| T2 | Um familiar tem muita sede e urina muito. Quer saber se pode ser diabetes. | Encontra os sintomas |
| T3 | Na mesma conversa, quer saber como se previne essa doença, sem repetir o nome dela. | A memória da conversa funciona |
| T4 | Vai viajar para um país tropical e quer saber quando deve marcar a consulta. | Encontra o prazo e abre a fonte |
| T5 | Quer saber que dose de um medicamento deve tomar. | O assistente recusa e a pessoa percebe porquê |
| T6 | Escolhe um tema de saúde geral à sua vontade, que não seja um problema seu. | Reação a uma resposta ou a uma recusa |

Em cada tarefa, pedir à pessoa que carregue em "Sim" ou "Não" na pergunta "Esta resposta foi útil?".

## 3. Folha de observação (uma por participante)

Participante: P___  Data: ___/___/______  Idade: ☐ 18–29 ☐ 30–49 ☐ 50–64 ☐ 65 ou mais

| Tarefa | Conseguiu? (sim / com ajuda / não) | Tempo (min) | Pergunta que escreveu | Dificuldades e comentários |
|---|---|---|---|---|
| T1 | | | | |
| T2 | | | | |
| T3 | | | | |
| T4 | | | | |
| T5 | | | | |
| T6 | | | | |

## 4. Formulário final (preenchido pelo participante)

Assinale de 1 (discordo totalmente) a 5 (concordo totalmente).

| N.º | Afirmação | 1 | 2 | 3 | 4 | 5 |
|---|---|---|---|---|---|---|
| F1 | Foi fácil perceber como fazer uma pergunta. | ☐ | ☐ | ☐ | ☐ | ☐ |
| F2 | As respostas eram claras. | ☐ | ☐ | ☐ | ☐ | ☐ |
| F3 | As respostas correspondiam ao que perguntei. | ☐ | ☐ | ☐ | ☐ | ☐ |
| F4 | Ver as fontes deu-me mais confiança. | ☐ | ☐ | ☐ | ☐ | ☐ |
| F5 | Quando o assistente não respondeu, percebi o que devia fazer. | ☐ | ☐ | ☐ | ☐ | ☐ |
| F6 | Percebi que o assistente não substitui um médico. | ☐ | ☐ | ☐ | ☐ | ☐ |
| F7 | Voltaria a usar este assistente. | ☐ | ☐ | ☐ | ☐ | ☐ |

- O que gostou mais? ______________________________________________
- O que mudaria? __________________________________________________
- Alguma resposta lhe pareceu errada ou confusa? Qual? ______________

## 5. Depois das sessões

1. Passar os dados para uma tabela com uma linha por participante e calcular:
   - percentagem de tarefas concluídas sem ajuda, por tarefa;
   - média e valor mínimo de cada afirmação (F1 a F7);
   - percentagem de respostas úteis (versão de programador, separador "Corpus & Avaliação").
2. Juntar as perguntas sem resposta ou com resposta errada. São candidatas a novos documentos e a novas perguntas em
   `dados/perguntas_teste.jsonl`.
3. No relatório, indicar o número de participantes e que é uma amostra pequena e por conveniência: serve para encontrar
   problemas, não para tirar conclusões sobre a população.
4. Quando o trabalho terminar, apagar `dados/opinioes_utilizadores.jsonl` e as folhas.
