---
status: Superseded
date: 2019-04-02
decision-makers: Rafael Lima (CTO)
---

# ADR-004: Hospedagem de produção em uma VPS única

## Metadados

- **Status:** Superseded
- **Data:** 2019-04-02 (ata do kickoff técnico, seção 2: "Hospedagem: uma VPS contratada pelo Rafael; ele cuida do servidor e dos backups")
- **Decisores:** Rafael Lima
- **Relações:**
  - superseded by [ADR-011: Migração da produção da VPS para a AWS](ADR-011-migracao-da-producao-para-a-aws.md)

## Contexto e problema

O MVP precisava de um ambiente de produção até julho de 2019, e não havia equipe de infraestrutura. A ata do kickoff registra a hospedagem como um item de stack: "uma VPS contratada pelo Rafael; ele cuida do servidor e dos backups". No mesmo item, o e-mail sai pelo "SMTP do provedor da VPS por enquanto".

## Fatores de decisão

- **Needs Input:** as fontes não registram os critérios (custo, prazo, familiaridade) que levaram a uma VPS.

## Opções consideradas

1. **Uma VPS única** com nginx, PHP-FPM, PostgreSQL e cron na mesma máquina, a única opção registrada.
2. **Needs Input:** nenhuma alternativa (nuvem gerenciada, PaaS, mais de um servidor) aparece nas fontes de 2019.

## Decisão

Opção escolhida: **produção numa única VPS**, operada pelo Rafael.

Segundo o `docs/ARQUITETURA.md` (2019): "Produção roda numa única VPS: nginx, PHP-FPM, PostgreSQL e o cron no mesmo servidor, com backup diário do banco feito pelo provedor." O deploy era o script `scripts/deploy.sh` (`48fa4b5`). Ele entrava por SSH, rodava `php artisan down`, `git pull`, `composer install`, `migrate` e `tenants:migrate`, e depois `php artisan up`. O cron chamava `schedule:run` a cada minuto (`scripts/crontab`). Em 2020, o worker da fila passou a rodar na mesma VPS sob supervisor (`scripts/supervisor/horalis-worker.conf`, `e4cf1d5`).

**Needs Input: o porquê.** A ata registra a escolha, mas não o motivo.

## Consequências

### Positivas

- Operação simples para um time de duas pessoas: um único servidor e um script de deploy versionado no repositório.

### Negativas

- Todos os componentes disputavam a mesma máquina. Em 2020-02-11 e 2020-02-12, o #arquitetura registra que "o smtp da VPS fica lento de tarde" e que o Postgres "já fica apertado na VPS de tarde". Isso influenciou a escolha da fila ([ADR-007](ADR-007-fila-redis-com-worker-dedicado-para-lembretes.md)).
- Operação manual e concentrada numa pessoa. Em 2020-05-06 o disco chegou a 85% por causa de dumps antigos, e quem cuidava dos backups era o Rafael ("eu. tem dump velho lá, limpo hoje").
- O deploy tirava o sistema do ar durante as migrations, porque o script rodava `php artisan down`.
- A VPS foi substituída pela AWS em 2021: "a migração da VPS pra AWS terminou na sexta [...] a VPS desliga dia 30" (#arquitetura, 2021-06-07). O script de deploy, o crontab e a configuração do supervisor foram removidos em `cad4e26`.

## Needs Input

- **Needs Input:** por que uma VPS e não outro tipo de hospedagem. Quais alternativas foram consideradas e qual era o provedor.

## Evidências

- **Commits:** `48fa4b5` (2019-06-25, script de deploy na VPS e crontab), `e4cf1d5` (2020-02-12, worker sob supervisor na VPS), `cad4e26` (2021-06-08, remove o script de deploy da VPS).
- **Arquivos:** `scripts/deploy.sh`, `scripts/crontab`, `scripts/supervisor/horalis-worker.conf` (os três só existem no histórico), `docs/ARQUITETURA.md`.
- **Rastros:** `contexto/atas/2019-04-02-kickoff-tecnico.md` (seção 2), `docs/ARQUITETURA.md` (Infraestrutura), `contexto/slack/arquitetura.md` (2020-02-11, 2020-02-12, 2020-05-06, 2021-06-07).
