---
status: Superseded
date: 2019-06-03
decision-makers: Rafael Lima (CTO), Juliana Prado
---

# ADR-005: Lembretes enviados de forma síncrona por comando agendado no cron

## Metadados

- **Status:** Superseded
- **Data:** 2019-06-03 (#arquitetura, Rafael: "boa. por enquanto síncrono mesmo, são 3 clínicas"; implementação em `2187466`, 2019-06-04)
- **Decisores:** Rafael Lima, Juliana Prado
- **Relações:**
  - superseded by [ADR-007: Fila Redis com worker dedicado para o envio dos lembretes](ADR-007-fila-redis-com-worker-dedicado-para-lembretes.md)

## Contexto e problema

O escopo do MVP incluía o "lembrete do atendimento para o paciente por e-mail" (ata do kickoff, seção 1). A mesma ata define o mecanismo em linhas gerais: "Lembretes: comando agendado no cron (detalhes com a Juliana)". O e-mail sairia pelo "SMTP do provedor da VPS por enquanto".

Faltava decidir como o comando faria o envio.

## Fatores de decisão

- Volume pequeno. Rafael: "são 3 clínicas" (#arquitetura, 2019-06-03).
- Simplicidade para o prazo do MVP (ata do kickoff).

## Opções consideradas

1. **Comando agendado que seleciona e envia os e-mails ali mesmo, de forma síncrona.**
2. **Needs Input:** o "por enquanto" do Rafael indica que o time sabia que a solução era provisória. Nenhuma fonte de 2019, porém, registra qual alternativa (fila, envio assíncrono) foi considerada e adiada.

## Decisão

Opção escolhida: **1. Envio síncrono dentro do comando agendado**.

Juliana descreveu no #arquitetura em 2019-06-03: "comando `lembretes:enviar` no cron a cada 10 min, pega quem tem atendimento nas próximas 24h e manda". Rafael respondeu: "boa. por enquanto síncrono mesmo, são 3 clínicas".

No código (`2187466`), o `app/Console/Kernel.php` agenda `lembretes:enviar` a cada dez minutos. O comando percorre as clínicas trocando de schema, busca os agendamentos das próximas 24 horas sem `lembrete_enviado_em`, envia o e-mail na hora e grava `lembrete_enviado_em`. Na VPS, o crontab chama `schedule:run` a cada minuto (`48fa4b5`). Em `4115d91` ("nao mandar lembrete pra agendamento cancelado") o comando passou a selecionar só o status `agendado`. Com isso, agendamentos `confirmado` também ficaram sem lembrete. Esse filtro passou para o comando de enfileirar e só foi corrigido em 2025 (`c068e49`, "fix: lembrete para agendamento confirmado").

## Consequências

### Positivas

- Nenhum componente novo de infraestrutura: o cron da VPS e o SMTP do provedor bastavam.
- Rodava "em 20 segundos" com as três clínicas iniciais (Juliana, #arquitetura, 2020-02-11).

### Negativas

- O tempo do comando cresce com o volume. Em 2020-02-10, às 18h, ele levou 14 minutos. Como o agendamento dispara a cada 10 minutos, uma execução começava antes de a anterior acabar, e as duas pegavam os mesmos agendamentos. Resultado: pacientes recebendo o lembrete "duas vezes, às vezes três" (#arquitetura, 2020-02-11).
- O envio dependia da latência do SMTP. "o envio é síncrono, uma conexão smtp por e-mail, e o smtp da VPS fica lento de tarde" (Juliana, 2020-02-11).
- A decisão foi substituída em fevereiro de 2020 pela fila com worker dedicado ([ADR-007](ADR-007-fila-redis-com-worker-dedicado-para-lembretes.md)). O comando `lembretes:enviar` foi trocado por `lembretes:enfileirar` em `d79772d`.

## Divergências entre as fontes

- **Autoria e data da implementação.** A ata do kickoff põe os lembretes com a Juliana (seção 4, Divisão de responsabilidades: "marcação e lembretes por e-mail"). É ela quem anuncia no #arquitetura, em 2019-06-03 às 15:40: "lembrete por e-mail pronto". O commit que leva o comando à `main`, porém, é o `2187466`, com autoria do Rafael Lima, em **2019-06-04** às 15:10, um dia depois do anúncio. A migration de `lembrete_enviado_em`, criada nesse commit, traz no nome o mesmo carimbo (2019-06-04, 15:10).
  - **Fonte adotada para a data: a conversa de 2019-06-03.** É nela que o mecanismo é descrito e que o Rafael aprova o envio síncrono. O commit registra a implementação um dia depois. As duas datas ficam dentro da janela da decisão.
  - **Fonte adotada para o que foi decidido: as duas, porque concordam.** O código de `2187466` faz o que a Juliana descreveu: agendamento a cada dez minutos, janela das próximas 24 horas e envio na própria execução do comando.
  - A divergência não muda o mecanismo nem o motivo da decisão. As fontes não explicam por que o código anunciado pela Juliana entrou na `main` no dia seguinte e com autoria do Rafael (ver Needs Input).

## Needs Input

- **Needs Input:** quais alternativas ao envio síncrono foram consideradas em 2019, se alguma foi.
- **Needs Input:** como o código anunciado como pronto pela Juliana em 2019-06-03 chegou à `main` em 2019-06-04 com autoria do Rafael (revisão, reescrita ou outro motivo). A ata previa "revisão de código entre Rafael e Juliana", mas o histórico não mostra esse processo.

## Evidências

- **Commits:** `2187466` (2019-06-04, lembrete de consulta por e-mail), `4115d91` (2019-07-05, não mandar lembrete para cancelado), `c068e49` (2025-04-15, correção para confirmados), `48fa4b5` (2019-06-25, crontab na VPS), `d79772d` (2020-02-17, substituição por `lembretes:enfileirar`).
- **Arquivos:** `app/Console/Commands/EnviarLembretes.php` e `app/Mail/LembreteConsulta.php` (só no histórico), `app/Console/Kernel.php`, `database/migrations/2019_06_04_151000_add_lembrete_enviado_em_to_agendamentos_table.php`.
- **Rastros:** `contexto/atas/2019-04-02-kickoff-tecnico.md` (seções 1, 2 e 4), `contexto/slack/arquitetura.md` (2019-06-03, 2020-02-11), `docs/ARQUITETURA.md` (Lembretes).
