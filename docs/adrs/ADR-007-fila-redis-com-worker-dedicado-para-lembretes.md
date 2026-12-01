---
status: Accepted
date: 2020-02-12
decision-makers: Rafael Lima (CTO), Marcos Teixeira, Juliana Prado
---

# ADR-007: Fila Redis com worker dedicado para o envio dos lembretes

## Metadados

- **Status:** Accepted
- **Data:** 2020-02-12 (#arquitetura, Rafael: "fechado: redis + worker dedicado"; mesmo dia do commit `e4cf1d5`)
- **Decisores:** Rafael Lima, Marcos Teixeira, Juliana Prado
- **Relações:**
  - supersedes [ADR-005: Lembretes enviados de forma síncrona por comando agendado no cron](ADR-005-lembretes-sincronos-por-comando-agendado-no-cron.md)
  - relates to [ADR-011: Migração da produção da VPS para a AWS](ADR-011-migracao-da-producao-para-a-aws.md)

## Contexto e problema

Em fevereiro de 2020 a Clínica Movimento reclamou que pacientes recebiam o lembrete "duas vezes, às vezes três". Marcos achou a causa: o `lembretes:enviar` ([ADR-005](ADR-005-lembretes-sincronos-por-comando-agendado-no-cron.md)) levou 14 minutos às 18h. Como o cron o chama a cada 10 minutos, "a próxima execução começa antes da anterior acabar e as duas pegam os mesmos agendamentos". Juliana completou: "o envio é síncrono, uma conexão smtp por e-mail, e o smtp da VPS fica lento de tarde" (#arquitetura, 2020-02-11).

## Fatores de decisão

- Tirar o envio, que é lento, de dentro do comando agendado. Rafael: "então vamos tirar o envio de dentro do comando".
- Não sobrecarregar o PostgreSQL, que "já fica apertado na VPS de tarde" (Rafael, 2020-02-12).
- Não abrir infraestrutura nova só para isso. A empresa não estava na AWS.
- Não despachar o mesmo lembrete duas vezes se o worker atrasar (Juliana, 2020-02-12).

## Opções consideradas

1. **Só `withoutOverlapping` no agendamento**, como paliativo (Rafael, 2020-02-11).
2. **Fila com driver `database`**, "o mais fácil, não precisa subir nada novo, só a tabela jobs" (Marcos).
3. **Fila no Amazon SQS.**
4. **Fila no Redis com um worker em contêiner separado.**

## Decisão

Opção escolhida: **4. Fila no Redis com worker dedicado**, com o `withoutOverlapping` da opção 1 aplicado junto.

Por que as outras foram recusadas (#arquitetura, 2020-02-11 e 2020-02-12):

- **Opção 1, sozinha:** "a execução seguinte só pula e os lembretes atrasam. resolve a duplicação, não o tempo" (Juliana). Ficou como complemento: "o withoutOverlapping entra junto" (Rafael).
- **Opção 2:** Rafael: "database eu não queria. o worker fica fazendo polling e lock na tabela jobs o tempo todo, isso pesaria no Postgres, que já fica apertado na VPS de tarde". Na mensagem seguinte: "e ainda tem a dúvida de em qual schema essa tabela ficaria".
- **Opção 3:** "sqs seria legal mas a gente nem tá na aws" (Juliana). Rafael: "não vou abrir conta na aws só pra ter fila. se um dia a gente for pra lá a gente revê".
- **Opção 4:** "sobe um container de redis na VPS e roda o worker num container separado" (Marcos). Juliana: "redis eu topo, é leve".

Como ficou, nas palavras do Rafael: o comando "vira `lembretes:enfileirar`, só seleciona o que tem que sair e despacha um job por lembrete". O job `EnviarLembreteAgendamento` vai para a fila `notificacoes`, separada da `default` "pq vai ter outras coisas lá". A trava contra despacho duplicado é "um lock no cache por agendamento" (Marcos), com `Cache::add` em `8142e75`. Falhas ficam na tabela `failed_jobs` (`6252025`).

## Consequências

### Positivas

- "o enfileirar tá rodando em 3 segundos agora" (Juliana, 2020-02-17). No dia seguinte: "nenhuma reclamação de duplicado desde ontem" (Marcos, 2020-02-18).
- Lembretes que falham podem ser reprocessados. No incidente de 2022-04-12, os jobs "ficaram no Redis e puderam ser reprocessados" com `queue:retry` (postmortem).
- A fila separada e o job único foram a base para trocar o canal de envio sem mexer no agendamento ([ADR-008](ADR-008-sms-via-twilio-atras-da-interface-canal-lembrete.md)).

### Negativas

- Dois componentes novos para operar: o Redis e o processo worker. Na VPS o worker rodava sob supervisor (`scripts/supervisor/horalis-worker.conf`).
- Os parâmetros do job e do worker precisam ser coerentes entre si. Em 2024-03-11, com o Twilio instável, "o job tava com timeout de 120s e 5 tentativas, e o worker com o timeout default de 60s. o worker matava o job antes, ele voltava pra fila, e às vezes o SMS já tinha saído" (Thiago, 2024-03-12). Os valores foram ajustados em `83763e2`: job com `$timeout = 30`, `$tries = 3` e `$backoff` de 30, 120 e 300 s; worker com `--tries=3 --timeout=60`. O `retry_after` da conexão Redis, que precisa ser maior que o timeout do worker, "já tá em 90" (Thiago) e não mudou nesse commit.
- Durante o deploy travado de 2022-04-12, o worker acumulou falhas de lembretes das clínicas não migradas e teve de ser pausado à mão (postmortem).

## Needs Input

- **Needs Input:** em 2020 o SQS foi recusado porque a empresa não estava na AWS ("se um dia a gente for pra lá a gente revê"). A Horalis foi para a AWS em 2021 ([ADR-011](ADR-011-migracao-da-producao-para-a-aws.md)) e a fila continuou no Redis, agora no ElastiCache (#arquitetura, 2021-06-07; postmortem). Nenhuma fonte registra se o SQS foi reavaliado.

## Evidências

- **Commits:** `e4cf1d5` (2020-02-12, Redis e worker no compose), `2fb26b9` (2020-02-13, job de envio do lembrete), `d79772d` (2020-02-17, `lembretes:enviar` vira `lembretes:enfileirar` com `withoutOverlapping`), `6252025` (2020-02-19, tabela de failed jobs), `8142e75` (2020-02-27, trava contra lembrete duplicado), `83763e2` (2024-03-12, timeout, tries e backoff).
- **Arquivos:** `app/Jobs/EnviarLembreteAgendamento.php`, `app/Console/Commands/EnfileirarLembretes.php`, `app/Console/Kernel.php`, `config/queue.php`, `docker-compose.yml`, `database/migrations/2019_08_19_000000_create_failed_jobs_table.php`, `scripts/supervisor/horalis-worker.conf` (só no histórico).
- **Rastros:** `contexto/slack/arquitetura.md` (2020-02-11 a 2020-02-18; 2021-06-07; 2024-03-12 e 2024-03-13), `docs/postmortems/2022-04-12-deploy-travado.md`.
