---
status: Accepted
date: 2021-08-10
decision-makers: Rafael Lima (CTO), Thiago Fonseca, Juliana Prado
---

# ADR-013: Sessão e cache da aplicação no Redis compartilhado entre as instâncias

## Metadados

- **Status:** Accepted
- **Data:** 2021-08-10 (#arquitetura, Rafael: "e no mesmo movimento a sessão vai pro Redis, que a gente já tem no ElastiCache"; implementação em `4e96d46`, 2021-08-17)
- **Decisores:** Rafael Lima, Thiago Fonseca, Juliana Prado
- **Relações:**
  - depends on [ADR-011: Migração da produção da VPS para a AWS](ADR-011-migracao-da-producao-para-a-aws.md)
  - depends on [ADR-007: Fila Redis com worker dedicado para o envio dos lembretes](ADR-007-fila-redis-com-worker-dedicado-para-lembretes.md)
  - relates to [ADR-012: Anexos no S3 privado, com download por URL pré-assinada](ADR-012-anexos-no-s3-com-url-pre-assinada.md)

## Contexto e problema

No mesmo incidente dos anexos ([ADR-012](ADR-012-anexos-no-s3-com-url-pre-assinada.md)), Thiago notou outra reclamação: "gente sendo deslogada do nada". Juliana explicou: "sessão também tá em arquivo, storage/framework/sessions. trocou de instância, perdeu a sessão" (#arquitetura, 2021-08-10). A sessão em arquivo era o padrão do Laravel, descrito no `docs/ARQUITETURA.md` ("A sessão é a padrão do Laravel, em arquivo").

## Fatores de decisão

- Rodar mais de uma instância atrás do balanceador sem deslogar a equipe.
- Aproveitar o que já existe. Rafael: "que a gente já tem no ElastiCache"; "sessão é só SESSION_DRIVER=redis, usa a conexão que já existe". O Redis existia por causa da fila ([ADR-007](ADR-007-fila-redis-com-worker-dedicado-para-lembretes.md)).

## Opções consideradas

1. **Manter a sessão em arquivo**, o padrão do framework. Não funciona com mais de uma instância.
2. **Sessão no Redis (ElastiCache) já usado pela fila.**

## Decisão

Opção escolhida: **2. Sessão no Redis.** O commit `4e96d46` troca o padrão de `SESSION_DRIVER` para `redis` (`config/session.php`) e, no mesmo commit, também o de `CACHE_DRIVER` para `redis` (`config/cache.php`).

## Consequências

### Positivas

- As duas instâncias voltaram ao balanceador em 2021-08-18: "sessão no redis, duas instâncias de volta no balanceador" (Thiago).
- O cache também passou a ser compartilhado. Isso importa porque a trava contra lembrete duplicado usa `Cache::add` ([ADR-007](ADR-007-fila-redis-com-worker-dedicado-para-lembretes.md)).

### Negativas

- O Redis concentra fila, cache e sessão. O README da Camila (versão de `dafd64b`) descreve o serviço assim: "redis | filas, cache e sessão". Indisponibilidade do Redis afeta login no painel, enfileiramento de lembretes e a trava de duplicidade ao mesmo tempo.

## Needs Input

- **Needs Input:** por que o cache também foi para o Redis no mesmo commit. A discussão de 2021-08-10 fala só da sessão.
- **Needs Input:** se outras opções foram consideradas, como sessão em banco ou sessão fixa por instância no balanceador.

## Evidências

- **Commits:** `4e96d46` (2021-08-17, sessões no Redis), `8142e75` (2020-02-27, trava de duplicidade com `Cache::add`).
- **Arquivos:** `config/session.php`, `config/cache.php`, `.env.example`, `app/Console/Commands/EnfileirarLembretes.php`, `README.md` (na versão do commit `dafd64b`).
- **Rastros:** `contexto/slack/arquitetura.md` (2021-08-10 e 2021-08-18), `docs/ARQUITETURA.md` (Autenticação).
