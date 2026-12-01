---
status: Accepted
date: 2021-02-17
decision-makers: Rafael Lima (CTO), Beatriz Nogueira, Marcos Teixeira
---

# ADR-009: API REST versionada na URL (`/api/v1`), dentro do monólito, para o app do paciente

## Metadados

- **Status:** Accepted
- **Data:** 2021-02-17 (#arquitetura, Rafael: "vai de URL. simples" e "fechado: REST, /api/v1, Sanctum com um token por dispositivo")
- **Decisores:** Rafael Lima, Beatriz Nogueira, Marcos Teixeira
- **Relações:**
  - depends on [ADR-001: Monólito Laravel com telas Blade renderizadas no servidor](ADR-001-monolito-laravel-com-blade-renderizado-no-servidor.md)

## Contexto e problema

Em fevereiro de 2021 Rafael e Beatriz fecharam o escopo da primeira versão do app do paciente: "ver horários livres, marcar, ver os agendamentos e cancelar". Até então o sistema era só o painel em Blade. Beatriz: "vou precisar de uma API. hoje tudo é Blade, né?". Era preciso decidir o estilo e o versionamento da API e onde ela ficaria.

## Fatores de decisão

- Não dá para forçar a atualização de um app de loja. Beatriz: "tem paciente que vai ficar meses com a versão velha instalada [...] então a gente não pode quebrar contrato".
- Visibilidade e roteamento simples. Beatriz: "na URL é mais fácil de enxergar no log e de rotear. e no app é só a base url".
- Simplicidade (Rafael: "vai de URL. simples").

## Opções consideradas

1. **REST com a versão na URL (`/api/v1/...`)**, no mesmo monólito, em `routes/api.php`. Proposta da Beatriz.
2. **REST com a versão no header.** Marcos: "versão no header não seria mais 'correto'?".
3. **API GraphQL.** Planejada no `docs/ARQUITETURA.md` de 2019 ("App do paciente em React Native, consumindo uma API GraphQL"). Não aparece na discussão de 2021.

## Decisão

Opção escolhida: **1. REST com versão na URL, dentro do monólito.**

Rafael: "tudo blade. a api mora no mesmo monolito, em routes/api.php". Sobre o versionamento, Beatriz explicou a regra: "se mudar muito, vira /api/v2 e a v1 continua viva até o pessoal atualizar". A opção 2 foi recusada pelos motivos de log e roteamento já citados ("até seria [mais correto], mas na URL é mais fácil de enxergar no log e de rotear").

No código, as rotas ficam sob `Route::prefix('v1')` em `routes/api.php`, os controllers em `app/Http/Controllers/Api/V1/` e a serialização em `app/Http/Resources/AgendamentoResource.php`. A API entrou em produção em 2021-03-24 (#arquitetura). Hoje são cinco rotas: `POST /api/v1/auth/token`, `GET /api/v1/horarios`, `GET` e `POST /api/v1/agendamentos` e `DELETE /api/v1/agendamentos/{id}`. O `POST` aceita `reagendar_de` desde `09c6423`.

## Consequências

### Positivas

- O contrato se manteve estável. A atualização para Laravel 10 "não mudou nada pra fora" (2023-07-05), e "o app 3.0 continua usando /api/v1, não precisou de v2" (Beatriz, 2023-08-01).
- A API reusa os models, a multi-tenancy e o serviço de disponibilidade do painel. Desde `8cd4f7d` (2025), os horários livres da API usam o mesmo `app/Agenda/Disponibilidade.php` do painel.

### Negativas

- O app depende do mesmo deploy e do mesmo banco do painel. No incidente de 2022-04-12, `GET /api/v1/agendamentos` e o fluxo de marcação deram erro 500 junto com o painel (postmortem).
- Entre 2022 e 2023, a API recebeu correções isoladas em regras de agenda: fuso da clínica (`a00525b`), bloqueios (`0ff7246`) e agendamentos cancelados (`70931e1`). Em 2025 a lógica de disponibilidade foi unificada num serviço usado pelo painel e pela API (`e3b2252`, `8cd4f7d`).
- O contrato da v1 foi rascunhado num workspace do Postman (#arquitetura, 2021-02-22) e não está versionado no repositório. Em 2022 o link do README apontava para um workspace antigo (#arquitetura, 2022-01-19).

## Divergências entre as fontes

- **Estilo da API.** O `docs/ARQUITETURA.md` (julho de 2019, "Próximos passos") previa uma API GraphQL para o app. A discussão de 2021 no #arquitetura decide por REST, e o código confirma REST. **Fonte adotada: o #arquitetura de 2021, junto com o código.** É a decisão efetivamente tomada e implementada, registrada por quem decidiu, na época da implementação. O `docs/ARQUITETURA.md` era um plano e não foi atualizado depois de julho de 2019.

## Needs Input

- **Needs Input:** se GraphQL chegou a ser avaliado e descartado em 2021, e por quê. A discussão não o menciona.
- **Needs Input:** se foi considerado separar a API do monólito, como Rafael ressalvou no kickoff de 2019 ("pode fazer sentido rever no futuro se houver app"). O registro de 2021 só afirma que a API "mora no mesmo monolito".

## Evidências

- **Commits:** `4381c6b` (2021-03-02, instala Sanctum e prepara `routes/api.php`), `e75f608` (2021-03-04, login do paciente por token), `c1f87bc` (2021-03-09, horários livres), `5d1b376` (2021-03-11, agendamentos do paciente), `b267361` (2021-03-17, cancelamento), `4f09b9c` (2021-03-23, testes da v1), `09c6423` (2024-01-16, reagendamento), `8cd4f7d` (2025-02-18, horários livres pelo serviço de disponibilidade).
- **Arquivos:** `routes/api.php`, `app/Http/Controllers/Api/V1/AgendamentoController.php`, `app/Http/Controllers/Api/V1/HorarioController.php`, `app/Http/Controllers/Api/V1/AuthController.php`, `app/Http/Resources/AgendamentoResource.php`, `tests/Feature/Api/AgendamentosTest.php`.
- **Rastros:** `contexto/slack/arquitetura.md` (2021-02-17, 2021-02-22, 2021-03-24, 2022-01-19, 2023-07-05, 2023-08-01), `docs/ARQUITETURA.md` (Próximos passos), `docs/postmortems/2022-04-12-deploy-travado.md` (Impacto).
