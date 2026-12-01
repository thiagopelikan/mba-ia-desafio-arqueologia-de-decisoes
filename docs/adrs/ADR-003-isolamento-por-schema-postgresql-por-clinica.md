---
status: Superseded
date: 2019-04-02
decision-makers: Rafael Lima (CTO), Helena Duarte (CEO), Juliana Prado
---

# ADR-003: Isolamento das clínicas com um schema PostgreSQL por clínica

## Metadados

- **Status:** Superseded
- **Data:** 2019-04-02 (ata do kickoff técnico, seção 3, "Decidido: isolamento por um schema por clínica no banco")
- **Decisores:** Rafael Lima, Helena Duarte, Juliana Prado
- **Relações:**
  - superseded by [ADR-015: Schema único com `tenant_id` e escopo global na aplicação](ADR-015-schema-unico-com-tenant-id-e-escopo-global.md)
  - depends on [ADR-002: PostgreSQL como banco de dados](ADR-002-postgresql-como-banco-de-dados.md)

## Contexto e problema

O sistema guarda dados de saúde de pacientes, que a LGPD trata como dados sensíveis. Helena trouxe ao kickoff a orientação do advogado da empresa, Dr. Otávio: os dados de cada clínica deveriam ficar "isolados uns dos outros da forma mais forte que for viável, para que um erro de programação não exponha pacientes de uma clínica para outra".

O problema era como separar os dados de várias clínicas num único sistema.

## Fatores de decisão

- Dados sensíveis de saúde e a orientação jurídica de isolamento forte (ata do kickoff, seção 3).
- Resistência a erro de programação: uma consulta esquecida não pode enxergar outra clínica.

## Opções consideradas

1. **Um schema por clínica** (`clinica_<slug>`) no mesmo banco, todos com as mesmas tabelas. A aplicação aponta para o schema certo a cada requisição.
2. **Banco único com uma coluna `clinica_id` em cada tabela**, filtrando por ela nas consultas.

## Decisão

Opção escolhida: **1. Um schema por clínica**.

A ata recusa a opção 2 "pelo risco de vazamento de dados entre clínicas: basta uma consulta sem o filtro para mostrar dados de outra clínica. Com schemas separados, uma consulta esquecida não enxerga outra clínica."

Como foi implementado (commits de maio de 2019 e `docs/ARQUITETURA.md`):

- O schema `public` guarda `tenants` (as clínicas e o nome do schema de cada uma) e `users`.
- Cada clínica tem as tabelas do dia a dia no seu schema. As migrations delas ficam em `database/migrations/tenant`.
- O middleware `DefinirSchemaTenant` identifica a clínica do usuário logado e troca o `search_path` para `clinica_<slug>, public` (`7a4da6a`).
- O comando `tenants:migrate` roda as migrations da clínica em todos os schemas (`797ec44`), e `tenants:criar` cria o registro, o schema e o usuário admin de uma clínica nova (`47031f4`).

## Consequências

### Positivas

- Isolamento físico: segundo o `docs/ARQUITETURA.md`, "um filtro esquecido numa consulta não tem como mostrar o paciente de outra clínica".

### Negativas

- Rafael já tinha previsto no kickoff que seria "preciso um jeito de rodar as migrations em todos os schemas e de criar o schema quando uma clínica nova entrar". Daí nasceram `tenants:migrate` e `tenants:criar`.
- Exigia disciplina na criação de migrations. O `docs/ARQUITETURA.md` avisa: "Se for para a pasta normal, a tabela é criada só no `public` e a tela quebra."
- Tudo o que roda fora de uma requisição web precisava trocar de schema: o comando de lembretes e o job da fila (`2187466`, `2fb26b9`). Em 2020 isso levantou "a dúvida de em qual schema" ficaria a tabela de uma fila em banco (#arquitetura, 2020-02-12). Em 2021, a tabela de tokens da API ficou no schema da clínica, e o app passou a mandar o slug no login e no header `X-Clinica` (#arquitetura, 2021-02-18; `e75f608`).
- O tempo de deploy cresce com o número de clínicas. Em 2022-04-12, uma migration com índice levou cerca de 5h30 para passar pelos 380 schemas, e as clínicas ainda não migradas ficaram com erro 500 no painel e no app (postmortem). Em 2020, com cerca de 60 clínicas, uma migration parecida levava uns 10 minutos (postmortem). O comando recebeu remendos ao longo do tempo: barra de progresso (`6d40f5d`), seguir adiante se um schema falhar (`827eee1`) e tempo de cada schema no log (`d2bbdab`, ação do postmortem).
- O incidente levou à reavaliação do modelo e à substituição por [ADR-015](ADR-015-schema-unico-com-tenant-id-e-escopo-global.md). O schema por clínica foi removido do código em `827b1b7` (2022-06-28), e a coluna `tenants.schema` foi apagada pela migration `database/migrations/2022_06_28_113000_remove_schema_from_tenants_table.php`.

## Needs Input

- **Needs Input:** a opção "um banco por clínica" só aparece nas fontes em 2022 (ata de 2022-05-20, opção b). Não há registro de que tenha sido considerada em 2019.

## Evidências

- **Commits:** `3b304c1` (2019-05-06, wip tenancy: model `Tenant` e `GerenciadorSchemas`), `7a4da6a` (2019-05-08, migrations da clínica separadas e `search_path` no middleware), `797ec44` (2019-05-10, `tenants:migrate`), `47031f4` (2019-05-17, `tenants:criar`), `827eee1` (2020-12-02), `d2bbdab` (2022-04-20), `827b1b7` (2022-06-28, remoção).
- **Arquivos:** `app/Tenancy/GerenciadorSchemas.php`, `app/Http/Middleware/DefinirSchemaTenant.php`, `app/Console/Commands/TenantsMigrate.php`, `app/Console/Commands/CriarTenant.php` (os quatro só existem no histórico), `database/migrations/2019_05_06_140000_create_tenants_table.php`, `database/migrations/2022_06_28_113000_remove_schema_from_tenants_table.php`.
- **Rastros:** `contexto/atas/2019-04-02-kickoff-tecnico.md` (seção 3), `docs/ARQUITETURA.md` (Banco de dados e clínicas), `contexto/slack/arquitetura.md` (2019-05-14, 2020-02-12, 2021-02-18), `docs/postmortems/2022-04-12-deploy-travado.md`.
