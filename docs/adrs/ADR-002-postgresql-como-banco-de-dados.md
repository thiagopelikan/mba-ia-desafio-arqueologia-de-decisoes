---
status: Accepted
date: 2019-04-01
decision-makers: Rafael Lima (CTO)
---

# ADR-002: PostgreSQL como banco de dados

## Metadados

- **Status:** Accepted
- **Data:** 2019-04-01 (commit `c5c258b`, projeto inicial já configurado com PostgreSQL; confirmado na ata do kickoff de 2019-04-02: "Banco: Postgres (o Rafael já deixou configurado)")
- **Decisores:** Rafael Lima (segundo a ata, ele já tinha deixado o banco configurado)
- **Relações:** nenhuma relação de saída

## Contexto e problema

O MVP precisava de um banco relacional para agenda, pacientes e usuários. A ata do kickoff trata o banco num único item de "Outros pontos de stack": "Banco: Postgres (o Rafael já deixou configurado)". O commit inicial, um dia antes da reunião, já sobe `postgres:11` no `docker-compose.yml` e usa `DB_CONNECTION=pgsql` no `.env.example`.

## Fatores de decisão

- **Needs Input:** nenhuma fonte registra os critérios usados para escolher o banco.

## Opções consideradas

1. **PostgreSQL**, a única opção registrada.
2. **Needs Input:** nenhuma alternativa aparece nas fontes. A ata só registra o fato consumado.

## Decisão

Opção escolhida: **PostgreSQL** como único banco relacional da aplicação.

**Needs Input: o porquê.** As fontes não dizem por que PostgreSQL. A ata registra apenas que "o Rafael já deixou configurado", sem motivo. O LEIA-ME de `contexto/` avisa que, para algumas coisas, a resposta do time atual foi "sempre foi assim".

## Consequências

### Positivas

- O isolamento por clínica decidido no mesmo kickoff usou recursos do PostgreSQL: um schema por clínica e troca de `search_path` por requisição ([ADR-003](ADR-003-isolamento-por-schema-postgresql-por-clinica.md); `docs/ARQUITETURA.md`).
- Em 2022 o time avaliou o Row Level Security do PostgreSQL como opção de multi-tenancy. A opção foi descartada por outros motivos (ata de 2022-05-20, opção c).
- A busca de pacientes por nome usa `ilike`, operador do PostgreSQL (`app/Http/Controllers/PacienteController.php`).
- Em produção, o banco foi para o Amazon RDS na migração para a AWS ([ADR-011](ADR-011-migracao-da-producao-para-a-aws.md); postmortem de 2022-04-12). No ambiente de desenvolvimento a versão foi atualizada várias vezes: 13 (`ea99585`), 15 (`3962b4f`) e 16 (`c83bd4a`). Hoje é `postgres:16.15-alpine`.

### Negativas

- O código depende de recursos específicos do PostgreSQL. Isso inclui `ilike` hoje e, até 2022, schemas e `search_path`. Trocar de banco exigiria reescrever esses pontos.
- Na VPS de 2019 a 2021, o banco dividia a máquina com a aplicação e ficava "apertado [...] de tarde" (Rafael, #arquitetura, 2020-02-12). Isso pesou contra usar o próprio Postgres como fila ([ADR-007](ADR-007-fila-redis-com-worker-dedicado-para-lembretes.md)).

## Needs Input

- **Needs Input:** por que PostgreSQL. Experiência prévia, recurso de schemas para a multi-tenancy, custo ou outro motivo: nenhuma fonte responde.
- **Needs Input:** se outras opções foram consideradas e quem participou da escolha antes do kickoff.

## Evidências

- **Commits:** `c5c258b` (2019-04-01, compose com `postgres:11` e `DB_CONNECTION=pgsql`), `ea99585` (2022-01-18, Postgres 13), `3962b4f` (2023-04-11, Postgres 15), `c83bd4a` (2024-05-14, Postgres 16).
- **Arquivos:** `docker-compose.yml`, `.env.example`, `config/database.php`, `docker/Dockerfile` (extensões `pdo_pgsql` e `pgsql`), `app/Http/Controllers/PacienteController.php`.
- **Rastros:** `contexto/atas/2019-04-02-kickoff-tecnico.md` (seção 2, "Outros pontos de stack"), `contexto/LEIA-ME.md`, `docs/ARQUITETURA.md` (Banco de dados e clínicas), `docs/postmortems/2022-04-12-deploy-travado.md` (Contexto da infraestrutura).
