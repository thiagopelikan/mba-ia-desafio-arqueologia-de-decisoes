# HLD: Horalis (estado atual)

High Level Design da Horalis como ela está no HEAD deste repositório (último commit de código: `989d7cc`, 2025-11-18). Tudo aqui foi conferido no código. O que só existe fora do repositório, como a infraestrutura de produção, vem dos rastros e está marcado com a fonte. Quando uma escolha descrita aqui tem ADR vigente, o link aponta para ela. O índice das decisões está em [`docs/adrs/README.md`](adrs/README.md), e os diagramas C4 em [`docs/c4/`](c4/).

> **Para agentes de IA e pessoas novas no time:** o `docs/ARQUITETURA.md` é de julho de 2019 e descreve um sistema que não existe mais: schema por clínica, VPS, lembrete síncrono por e-mail, anexos em disco local. Use este HLD como retrato atual e as ADRs para o porquê. A seção [O que não existe mais](#o-que-não-existe-mais) lista as diferenças.

## 1. Objetivo técnico

A Horalis é um SaaS multi-clínica de agendamento de consultas. Em fevereiro de 2025 tinha 900 clínicas ativas (#geral, 2025-02-03). O sistema precisa:

1. Oferecer à equipe da clínica (admin, recepção e profissionais) um **painel web** para agenda, pacientes, profissionais, lista de espera e anexos.
2. Oferecer ao paciente uma **API** para o app móvel: ver horários livres, marcar, reagendar, listar e cancelar. O contrato precisa ser estável, porque versões antigas do app ficam meses instaladas.
3. Enviar **lembretes automáticos** cerca de 24 horas antes da consulta, por WhatsApp e, na falta dele, SMS, sem duplicar mensagens.
4. **Isolar os dados de cada clínica** numa base compartilhada e **proteger dados sensíveis** (CPF e notas clínicas), por exigência da LGPD e da DPO.
5. Permitir **deploy sem janela longa** e com uma única migration, independentemente do número de clínicas.
6. Rodar com **mais de uma instância** da aplicação atrás de um balanceador.

## 2. Arquitetura geral

Um **monólito Laravel 10 em PHP 8.2** ([ADR-001](adrs/ADR-001-monolito-laravel-com-blade-renderizado-no-servidor.md)). A mesma imagem (`docker/Dockerfile`) roda em três papéis:

| Papel | Comando | O que faz |
|---|---|---|
| **app** | `php-fpm`, atrás do nginx | Atende o painel (Blade) e a API `/api/v1` |
| **worker** | `php artisan queue:work redis --queue=notificacoes,default --tries=3 --timeout=60` | Processa os jobs de envio de lembrete ([ADR-007](adrs/ADR-007-fila-redis-com-worker-dedicado-para-lembretes.md)) |
| **scheduler** | `php artisan schedule:work` | Dispara `lembretes:enfileirar` a cada 10 minutos |

Armazenamento:

- **PostgreSQL**, num **schema único** em que todas as tabelas de clínica têm `tenant_id` ([ADR-002](adrs/ADR-002-postgresql-como-banco-de-dados.md), [ADR-015](adrs/ADR-015-schema-unico-com-tenant-id-e-escopo-global.md)).
- **Redis** para fila, cache e sessão ([ADR-007](adrs/ADR-007-fila-redis-com-worker-dedicado-para-lembretes.md), [ADR-013](adrs/ADR-013-sessao-e-cache-no-redis.md)).
- **S3** para os anexos ([ADR-012](adrs/ADR-012-anexos-no-s3-com-url-pre-assinada.md)).

Integrações externas: **WhatsApp Cloud API** da Meta, **Twilio** (SMS) e **Sentry** (erros).

```mermaid
flowchart LR
    equipe["Equipe da clínica<br/>(navegador)"]
    paciente["Paciente<br/>(app iOS/Android)"]
    subgraph horalis["Horalis"]
        nginx["nginx"]
        app["app<br/>PHP-FPM · Laravel 10"]
        worker["worker<br/>queue:work"]
        scheduler["scheduler<br/>schedule:work"]
        pg[("PostgreSQL<br/>schema único + tenant_id")]
        redis[("Redis<br/>fila · cache · sessão")]
        s3[("S3<br/>anexos")]
    end
    meta["WhatsApp Cloud API<br/>(Meta)"]
    twilio["Twilio SMS API"]
    sentry["Sentry"]

    equipe -->|HTTPS| nginx
    paciente -->|HTTPS JSON /api/v1| nginx
    equipe -.->|GET URL pré-assinada| s3
    nginx -->|FastCGI| app
    app -->|SQL| pg
    app -->|sessão, cache| redis
    app -->|PUT objeto, URL assinada| s3
    scheduler -->|SQL| pg
    scheduler -->|enfileira job| redis
    worker -->|consome job| redis
    worker -->|SQL| pg
    worker -->|HTTPS| meta
    worker -->|HTTPS| twilio
    app -.->|exceções| sentry
    worker -.->|exceções| sentry
```

### Ambientes

| | Desenvolvimento (no repositório) | Produção (segundo os rastros) |
|---|---|---|
| Orquestração | `docker-compose.yml`: `nginx`, `app`, `worker`, `scheduler`, `postgres`, `redis`, `s3` | AWS ([ADR-011](adrs/ADR-011-migracao-da-producao-para-a-aws.md)) |
| Banco | `postgres:16.15-alpine` (bancos `horalis` e `horalis_test`) | Amazon RDS (PostgreSQL), uma instância (postmortem de 2022) |
| Redis | `redis:7.2.16-alpine` | Amazon ElastiCache (#arquitetura, 2021-06-07; postmortem) |
| Objetos | S3Mock da Adobe (imagem 4.7.0), bucket `horalis-anexos` | Bucket S3 privado, com bloqueio de acesso público, criptografia e role só com put e get (#arquitetura, 2021-08-10) |
| Aplicação | um contêiner `app` atrás do `nginx` | ao menos duas instâncias atrás de um balanceador. O registro mais recente é o postmortem de 2022 (também no #arquitetura, 2021-08-18) |
| Canais de lembrete | driver `log` (`LEMBRETES_WHATSAPP_DRIVER` e `LEMBRETES_SMS_DRIVER`) | Meta e Twilio |
| Deploy | o `docker/entrypoint.sh` aguarda o banco e roda `migrate` e `db:seed` | "pela pipeline", que atualiza as instâncias, migra e reinicia o worker (postmortem). A pipeline não está no repositório. |

Os rastros não registram em que serviço de computação da AWS rodam os contêineres, nem se o nginx é usado em produção. Ver [ADR-011](adrs/ADR-011-migracao-da-producao-para-a-aws.md), Needs Input.

### O que não existe mais

O `docs/ARQUITETURA.md` (2019) descreve itens que **não fazem parte do sistema atual**:

| Item do documento de 2019 | Situação no HEAD |
|---|---|
| Um schema PostgreSQL por clínica, middleware `DefinirSchemaTenant` e comandos `tenants:migrate` e `tenants:criar` | Removidos em `827b1b7`. Hoje o schema é único, com `tenant_id` ([ADR-015](adrs/ADR-015-schema-unico-com-tenant-id-e-escopo-global.md)) |
| Produção numa VPS, deploy com `scripts/deploy.sh` e crontab | Substituídos pela AWS ([ADR-011](adrs/ADR-011-migracao-da-producao-para-a-aws.md)). Os scripts foram removidos em `cad4e26` |
| Lembrete por e-mail, síncrono, com `lembretes:enviar` | Hoje: fila e worker ([ADR-007](adrs/ADR-007-fila-redis-com-worker-dedicado-para-lembretes.md)), com WhatsApp e SMS ([ADR-016](adrs/ADR-016-whatsapp-cloud-api-como-canal-principal-com-fallback-sms.md)). O código de e-mail foi removido em `5b4aca3` |
| Anexos no disco local do servidor | Hoje no S3 ([ADR-012](adrs/ADR-012-anexos-no-s3-com-url-pre-assinada.md)) |
| Sessão em arquivo | Hoje no Redis ([ADR-013](adrs/ADR-013-sessao-e-cache-no-redis.md)) |
| Mailhog no compose de desenvolvimento | Removido em `9ca4b39`. Não há envio de e-mail no código |
| "Próximos passos": API GraphQL e microsserviço da agenda | Nunca implementados. A API é REST ([ADR-009](adrs/ADR-009-api-rest-versionada-na-url-dentro-do-monolito.md)) e a agenda continua no monólito |

## 3. Componentes

Componentes lógicos dentro do monólito. O nível de código está no [C3](c4/horalis-c3.puml).

| Componente | Onde | Responsabilidade | ADR |
|---|---|---|---|
| **Painel web** | `routes/web.php`, `app/Http/Controllers/*Controller.php`, `resources/views/` | Telas Blade: agenda do dia, novo agendamento, mudança de status, pacientes (cadastro, ficha e busca por nome ou CPF), profissionais, lista de espera e anexos | [001](adrs/ADR-001-monolito-laravel-com-blade-renderizado-no-servidor.md) |
| **Autenticação do painel** | `app/Http/Controllers/Auth/LoginController.php`, `config/auth.php` | Login por e-mail e senha, guard `web` (sessão), model `User` com `papel` (`admin`, `recepcao`, `profissional`) | [013](adrs/ADR-013-sessao-e-cache-no-redis.md) |
| **API v1 do paciente** | `routes/api.php`, `app/Http/Controllers/Api/V1/`, `app/Http/Resources/AgendamentoResource.php` | Token, horários livres, agendamentos do paciente (listar, criar, reagendar e cancelar) | [009](adrs/ADR-009-api-rest-versionada-na-url-dentro-do-monolito.md) |
| **Autenticação da API** | `config/sanctum.php`, `app/Models/Paciente.php` (`HasApiTokens`) | Tokens opacos do Sanctum, um por dispositivo | [010](adrs/ADR-010-autenticacao-do-app-com-tokens-opacos-do-sanctum.md) |
| **Multi-tenancy** | `app/Http/Middleware/IdentificarTenant.php`, `app/Tenancy/` | Define a clínica da requisição pelo usuário ou paciente autenticado e filtra e preenche `tenant_id` nos models | [015](adrs/ADR-015-schema-unico-com-tenant-id-e-escopo-global.md) |
| **Agenda (domínio)** | `app/Models/`, `app/Agenda/Disponibilidade.php`, `config/feriados.php` | Profissionais, serviços, disponibilidades semanais, bloqueios, feriados, conflito de horário e horários livres (usados pelo painel e pela API) | — |
| **Anexos** | `app/Anexos/ArmazenamentoAnexos.php`, `app/Http/Controllers/AnexoController.php` | Upload para o S3 em `tenants/{tenant}/agendamentos/{id}/` e download por URL pré-assinada de 10 minutos | [012](adrs/ADR-012-anexos-no-s3-com-url-pre-assinada.md) |
| **Proteção de dados** | `app/Criptografia/HashCpf.php`, casts `encrypted` em `Paciente` e `Agendamento` | CPF e notas clínicas cifrados. `cpf_hash` (HMAC-SHA256) para busca e unicidade | [014](adrs/ADR-014-criptografia-de-cpf-e-notas-clinicas-por-campo.md) |
| **Lembretes: enfileiramento** | `app/Console/Commands/EnfileirarLembretes.php`, `app/Console/Kernel.php` | A cada 10 minutos, seleciona por clínica os agendamentos das próximas 24 horas e despacha um job por lembrete | [007](adrs/ADR-007-fila-redis-com-worker-dedicado-para-lembretes.md) |
| **Lembretes: envio** | `app/Jobs/EnviarLembreteAgendamento.php`, `app/Lembretes/` | Monta a mensagem e envia pela cadeia `CanalComFallback` (WhatsApp e depois SMS). Grava `lembrete_enviado_em` | [008](adrs/ADR-008-sms-via-twilio-atras-da-interface-canal-lembrete.md), [016](adrs/ADR-016-whatsapp-cloud-api-como-canal-principal-com-fallback-sms.md) |
| **Eventos de agendamento** | `app/Events/AgendamentoStatusAlterado.php`, `app/Listeners/` | Na mudança de status: registra no log e, se cancelado, marca como avisadas as entradas da lista de espera do dia | — |
| **Comandos operacionais** | `app/Console/Commands/` | `relatorios:faltas {clinica} --mes=AAAA-MM` (taxa de faltas por profissional) e `pacientes:criptografar` (conversão de 2022) | — |
| **Health check** | `routes/web.php` | `GET /health` responde `{"status":"ok"}` | — |

## 4. Fluxo de requisição

### 4.1 Painel (exemplo: criar um agendamento)

1. O navegador envia `POST /agendamentos` (pelo balanceador, em produção). O nginx repassa por FastCGI ao PHP-FPM (`docker/nginx/default.conf`).
2. Os middlewares globais rodam: `TrustProxies` com `$proxies = '*'`, CORS, manutenção, tamanho do POST e trim. Em seguida vem o grupo `web`: cookies cifrados, sessão no Redis e CSRF.
3. `auth` autentica o `User` pela sessão. Em seguida, `tenant` (`IdentificarTenant`) carrega `Tenant::find($user->tenant_id)` e o grava no `TenantContext`, um singleton por requisição.
4. O controller valida a entrada, com `exists` filtrado pelo `tenant_id` da clínica. `Disponibilidade::diaBloqueado` verifica feriados e bloqueios, e `Disponibilidade::conflita` verifica se o profissional já tem agendamento sobreposto.
5. `Agendamento::create(...)`: o trait `BelongsToTenant` preenche o `tenant_id`, e o cast `encrypted` cifra `notas_clinicas` antes do `INSERT`.
6. A resposta redireciona para a agenda do dia. A view Blade lista os agendamentos, e todas as consultas Eloquent recebem `where tenant_id = ?` do `TenantScope`.

A mudança de status (`PATCH /agendamentos/{id}/status`) chama `Agendamento::alterarStatus`, que salva e dispara `AgendamentoStatusAlterado`. Os dois listeners rodam de forma síncrona na mesma requisição.

### 4.2 API do app (exemplo: marcar consulta)

```mermaid
sequenceDiagram
    autonumber
    participant App as App do paciente
    participant API as app (Laravel · /api/v1)
    participant PG as PostgreSQL
    App->>API: POST /api/v1/auth/token {email, senha, clinica, dispositivo}
    API->>PG: Tenant por slug, Paciente por e-mail (no contexto da clínica)
    API-->>App: 201 {token, tipo: Bearer}
    App->>API: GET /api/v1/horarios?profissional_id&servico_id&data (Bearer)
    API->>PG: personal_access_tokens → Paciente → Tenant (IdentificarTenant)
    API->>PG: disponibilidades, bloqueios, agendamentos do dia
    API-->>App: 200 {horarios: ["09:00", ...]}
    App->>API: POST /api/v1/agendamentos {profissional_id, servico_id, inicio, reagendar_de?}
    API->>PG: BEGIN, SELECT profissional FOR UPDATE
    alt horário ocupado
        API-->>App: 409 "Esse horário acabou de ser ocupado."
    else fora da agenda
        API-->>App: 422 "Horário fora da agenda do profissional."
    else livre
        API->>PG: INSERT agendamento, cancela o anterior se reagendar_de, COMMIT
        API-->>App: 201 AgendamentoResource
    end
```

As rotas protegidas usam `auth:sanctum` seguido de `tenant`. A clínica vem do paciente dono do token ([ADR-015](adrs/ADR-015-schema-unico-com-tenant-id-e-escopo-global.md), `9356b12`). O paciente só enxerga e altera os próprios agendamentos (`$request->user()->agendamentos()`). Um agendamento de outro paciente devolve 404 (`c982411`).

### 4.3 Lembretes (assíncrono)

```mermaid
sequenceDiagram
    autonumber
    participant S as scheduler
    participant PG as PostgreSQL
    participant R as Redis
    participant W as worker
    participant WA as WhatsApp Cloud API
    participant SMS as Twilio
    S->>S: a cada 10 min: lembretes:enfileirar (withoutOverlapping)
    loop para cada clínica
        S->>PG: agendamentos agendado/confirmado, sem lembrete_enviado_em,<br/>início entre agora e agora+24h (no fuso da clínica)
        S->>R: Cache::add("lembretes:enfileirado:{id}", 1h)
        S->>R: dispatch EnviarLembreteAgendamento(id) na fila notificacoes
    end
    W->>R: consome o job
    W->>PG: carrega o agendamento, sai se não estiver ativo ou se já foi enviado
    alt paciente com aceita_whatsapp e telefone
        W->>WA: POST /{versão}/{phone_number_id}/messages (template)
    end
    opt WhatsApp não aceito ou falhou, e há telefone
        W->>SMS: POST /Accounts/{sid}/Messages.json
    end
    W->>PG: UPDATE lembrete_enviado_em
    Note over W: se todos os canais falharem: FalhaNoEnvioDoLembrete,<br/>nova tentativa em 30 s, 120 s e 300 s (3 tentativas), depois failed_jobs
```

### 4.4 Anexos

- **Upload:** `POST /agendamentos/{id}/anexos`. Aceita até 10 MB nos tipos pdf, jpg, jpeg, png e txt. O arquivo vai para o S3 com `ContentType`, e uma linha é gravada em `anexos`.
- **Download:** `GET /anexos/{id}`. O `Anexo` é buscado com o escopo da clínica, e a resposta é um redirect para uma URL pré-assinada válida por 10 minutos. O navegador baixa direto do S3.

## 5. Modelo de dados

Um único schema PostgreSQL. Todas as tabelas de clínica têm `tenant_id` com chave estrangeira para `tenants` (`database/migrations/2022_06_09_162000_add_tenant_id_to_tabelas_da_clinica.php`; [ADR-015](adrs/ADR-015-schema-unico-com-tenant-id-e-escopo-global.md)).

```mermaid
erDiagram
    TENANTS ||--o{ USERS : "equipe"
    TENANTS ||--o{ PROFISSIONAIS : ""
    TENANTS ||--o{ SERVICOS : ""
    TENANTS ||--o{ PACIENTES : ""
    TENANTS ||--o{ AGENDAMENTOS : ""
    TENANTS ||--o{ BLOQUEIOS : ""
    TENANTS ||--o{ LISTA_ESPERA : ""
    PROFISSIONAIS ||--o{ DISPONIBILIDADES : "faixas semanais"
    PROFISSIONAIS |o--o{ BLOQUEIOS : "null = clínica toda"
    PACIENTES ||--o{ AGENDAMENTOS : ""
    PROFISSIONAIS ||--o{ AGENDAMENTOS : ""
    SERVICOS ||--o{ AGENDAMENTOS : "define a duração"
    AGENDAMENTOS ||--o{ ANEXOS : ""
    PACIENTES ||--o{ LISTA_ESPERA : ""
    PACIENTES ||--o{ PERSONAL_ACCESS_TOKENS : "tokenable"

    TENANTS {
        bigint id PK
        string nome
        string slug UK
        string timezone "padrão America/Sao_Paulo"
    }
    USERS {
        bigint id PK
        bigint tenant_id FK
        string email UK "único global"
        string password
        string papel "admin, recepcao, profissional"
    }
    PACIENTES {
        bigint id PK
        bigint tenant_id FK
        string nome
        text cpf "cifrado (cast encrypted)"
        string cpf_hash "HMAC-SHA256, indexado"
        string telefone
        string email "único por clínica"
        date data_nascimento
        string senha "hash, login do app"
        boolean aceita_whatsapp
    }
    AGENDAMENTOS {
        bigint id PK
        bigint tenant_id FK
        datetime inicio "horário local da clínica, sem fuso"
        datetime fim
        string status "agendado, confirmado, cancelado, faltou, realizado"
        text notas_clinicas "cifrado (cast encrypted)"
        timestamp lembrete_enviado_em
        string link_teleconsulta
        string convenio "indexado"
    }
    ANEXOS {
        bigint id PK
        bigint tenant_id FK
        string caminho "chave no S3"
        string nome_original
        string tipo
        int tamanho
    }
    LISTA_ESPERA {
        bigint id PK
        bigint tenant_id FK
        date data_desejada
        timestamp avisado_em
    }
    PERSONAL_ACCESS_TOKENS {
        bigint id PK
        string tokenable_type
        bigint tokenable_id
        string token UK "hash do token"
        timestamp expires_at
    }
```

Outras tabelas: `profissionais` (nome, especialidade, registro, ativo), `servicos` (nome, `duracao_minutos`), `disponibilidades` (`dia_semana`, `hora_inicio`, `hora_fim`), `bloqueios` (`data`, `data_fim`, `motivo`), `failed_jobs` (fila) e `password_resets` (herdada do skeleton).

Regras de dados relevantes:

- O fim do agendamento é o início mais a duração do serviço. Agendamentos não cancelados de um mesmo profissional não se sobrepõem (`Disponibilidade::conflita`).
- `inicio` e `fim` são gravados sem fuso, no horário local da clínica. O "agora" de cada clínica vem de `Tenant::agora()`, com o `timezone` da clínica (`81c9949`, `e3b2252`).
- Feriados fixos e móveis ficam em `config/feriados.php`, e não no banco.
- O `cpf` não é pesquisável. A busca e a unicidade por clínica usam `cpf_hash` ([ADR-014](adrs/ADR-014-criptografia-de-cpf-e-notas-clinicas-por-campo.md)).

## 6. Interfaces públicas

### 6.1 API do app do paciente: `/api/v1`, REST e JSON ([ADR-009](adrs/ADR-009-api-rest-versionada-na-url-dentro-do-monolito.md), [ADR-010](adrs/ADR-010-autenticacao-do-app-com-tokens-opacos-do-sanctum.md))

| Método e rota | Autenticação | Entrada | Saída |
|---|---|---|---|
| `POST /api/v1/auth/token` | nenhuma | `email`, `senha`, `clinica` (slug), `dispositivo?` | 201 `{token, tipo: "Bearer", paciente: {id, nome}}`; 422 credenciais inválidas |
| `GET /api/v1/horarios` | Bearer | `profissional_id`, `servico_id`, `data` (AAAA-MM-DD, não pode ser passada) | 200 `{data, profissional_id, servico_id, horarios: ["HH:MM"]}` |
| `GET /api/v1/agendamentos` | Bearer | `page?` | 200 lista paginada (20) de `AgendamentoResource` |
| `POST /api/v1/agendamentos` | Bearer | `profissional_id`, `servico_id`, `inicio` ("AAAA-MM-DD HH:MM"), `convenio?`, `reagendar_de?` | 201 `AgendamentoResource`; 409 horário ocupado; 422 fora da agenda |
| `DELETE /api/v1/agendamentos/{id}` | Bearer | — | 204; 404 se não for do paciente |

Todas passam pelo limitador `api`, de 60 requisições por minuto por usuário ou IP (`app/Providers/RouteServiceProvider.php`). Regra de evolução: mudança incompatível vira `/api/v2`, e a v1 continua no ar (#arquitetura, 2021-02-17).

### 6.2 Painel web (HTML, sessão)

`GET/POST /login`, `POST /logout`, `GET /agenda`, `GET /agendamentos/novo`, `POST /agendamentos`, `PATCH /agendamentos/{id}/status`, `POST /agendamentos/{id}/anexos`, `GET /anexos/{id}`, `GET /pacientes`, `GET /pacientes/busca`, `GET /pacientes/{id}`, `POST /pacientes`, `GET /profissionais` e `GET /lista-espera`. Todas, exceto login e logout, exigem `auth` e `tenant`.

### 6.3 Operação

- `GET /health`: devolve `{"status":"ok"}`.
- Comandos Artisan: `lembretes:enfileirar` (agendado), `relatorios:faltas {clinica} --mes=AAAA-MM` e `pacientes:criptografar`.

### 6.4 Integrações de saída

| Sistema | Protocolo | Uso | Configuração |
|---|---|---|---|
| WhatsApp Cloud API (Meta) | HTTPS REST (Graph API), Bearer | Mensagem de template `lembrete_consulta` em pt_BR | `WHATSAPP_TOKEN`, `WHATSAPP_PHONE_NUMBER_ID`, `WHATSAPP_TEMPLATE`, `WHATSAPP_API_VERSION` |
| Twilio | HTTPS REST, Basic Auth, form | SMS de fallback | `TWILIO_SID`, `TWILIO_TOKEN`, `TWILIO_FROM` |
| Amazon S3 | HTTPS (API S3) | Put de objetos e URL GET pré-assinada | `AWS_*`, bucket `AWS_BUCKET` |
| Sentry | HTTPS (SDK sentry-laravel 4) | Exceções e traces | `SENTRY_LARAVEL_DSN`, `SENTRY_TRACES_SAMPLE_RATE` |

## 7. Escalabilidade

- **Camada web horizontal.** As instâncias não guardam estado: sessão e cache ficam no Redis ([ADR-013](adrs/ADR-013-sessao-e-cache-no-redis.md)) e arquivos no S3 ([ADR-012](adrs/ADR-012-anexos-no-s3-com-url-pre-assinada.md)). O registro mais recente, o postmortem de 2022, descreve duas instâncias atrás do balanceador.
- **Deploy independente do número de clínicas.** Uma migration roda uma vez para todas as clínicas ([ADR-015](adrs/ADR-015-schema-unico-com-tenant-id-e-escopo-global.md)). Era o gargalo de 2022, quando 380 schemas levaram 5h30.
- **Lembretes desacoplados da requisição.** O scheduler só enfileira. O worker envia, com fila própria (`notificacoes`) e novas tentativas com espera crescente ([ADR-007](adrs/ADR-007-fila-redis-com-worker-dedicado-para-lembretes.md)). Mais workers aumentam a vazão de envio. A duplicidade é contida pela trava `Cache::add` e pela checagem de `lembrete_enviado_em` no job.
- **Banco.** Uma instância RDS (postmortem). Índices em `tenant_id` em todas as tabelas de clínica, em `pacientes.cpf_hash`, em `agendamentos.convenio` e em `lista_espera (tenant_id, data_desejada)`. O limite de conexões do RDS já era uma preocupação em 2022 (ata de 2022-05-20).
- **Pontos que crescem com o volume:**
  - O `lembretes:enfileirar` percorre todas as clínicas a cada 10 minutos, com uma consulta por clínica (900 clínicas em 2025).
  - A busca de pacientes por nome usa `ilike '%termo%'`. Em 2023 a maior clínica tinha cerca de 30 mil pacientes, e o time avaliou que "a busca de hoje no banco dá conta" (#geral, 2023-06-06).

## 8. Segurança

- **Isolamento entre clínicas.** É feito pelo escopo global `TenantScope` e pelo preenchimento automático de `tenant_id` (`BelongsToTenant`), com a clínica definida pelo usuário ou token autenticado. Não há separação física nem RLS ([ADR-015](adrs/ADR-015-schema-unico-com-tenant-id-e-escopo-global.md)). Os testes `tests/Feature/Tenancy/IsolamentoEntreClinicasTest.php` e `tests/Feature/Tenancy/IdentificarTenantTest.php` cobrem painel, busca por CPF, anexos e API.
- **Autenticação.** O painel usa sessão (guard `web`, senha com hash) com regeneração de sessão no login. A API usa token Sanctum, guardado como hash na tabela `personal_access_tokens` ([ADR-010](adrs/ADR-010-autenticacao-do-app-com-tokens-opacos-do-sanctum.md)). A senha do paciente usa o cast `hashed`. Ela é definida pela equipe da clínica no cadastro do painel (`7e10085`). A API não tem cadastro, troca nem recuperação de senha.
- **Autorização na API.** O paciente só acessa os próprios agendamentos, pela relação `paciente->agendamentos()`.
- **Dados sensíveis.**
  - `cpf` e `notas_clinicas` são cifrados pela aplicação (cast `encrypted`, chave `APP_KEY`). O `cpf_hash` usa uma chave própria (`CPF_HASH_KEY`) ([ADR-014](adrs/ADR-014-criptografia-de-cpf-e-notas-clinicas-por-campo.md)).
  - `cpf`, `cpf_hash` e `senha` ficam ocultos na serialização do model.
  - O disco do RDS é criptografado (e-mail da DPO, 2022-05-03).
- **Anexos.** O bucket é privado, com bloqueio de acesso público e criptografia, e a aplicação usa uma role só com put e get (#arquitetura, 2021-08-10). O download é por URL assinada de 10 minutos. O upload é limitado por tipo e a 10 MB (20 MB no nginx).
- **Web.** CSRF, cookies cifrados e `TrustProxies` aceitando qualquer proxy (`'*'`), por estar atrás do balanceador.
- **Limitação de taxa.** A API tem 60 requisições por minuto. O login do painel não tem limitação (ver riscos).
- **Sentry.** `send_default_pii` e os bindings de SQL vêm desligados por padrão (`config/sentry.php`).

## 9. Observabilidade

- **Erros:** Sentry, via o SDK oficial para Laravel, versão 4 (`4e03756`). No incidente de 2022 ele "detectou o problema em dois minutos e agrupou os erros por mensagem" (postmortem). A taxa de amostragem de traces vem de `SENTRY_TRACES_SAMPLE_RATE`, que é 0 no `.env.example`.
- **Logs:** canal `stderr` (`LOG_CHANNEL=stderr`, desde `69b2887`), que entrega aos logs do contêiner. A aplicação registra:
  - mudanças de status do agendamento, com agendamento, clínica, status anterior e novo, e usuário (`RegistrarMudancaDeStatus`);
  - avisos à lista de espera (`AvisarListaEspera`);
  - falha de cada canal de lembrete (`CanalComFallback`, nível warning);
  - em desenvolvimento, o conteúdo dos lembretes (`LogCanal`).
- **Fila:** jobs que esgotam as tentativas vão para `failed_jobs` e podem ser reprocessados com `queue:retry`, como no incidente de 2022 (postmortem). Não há painel de filas (Horizon) no projeto.
- **Saúde:** `GET /health` responde estático. Não verifica banco, Redis nem S3.
- **Métricas de negócio:** a taxa de faltas sai sob demanda pelo comando `relatorios:faltas`. O repositório não tem métricas, dashboards nem alertas definidos. O alerta do Sentry previsto no postmortem (mais de 500 eventos iguais em 5 minutos) não é verificável aqui.

## 10. Riscos

Riscos que identifiquei ao conferir o código e as fontes. Eles **não** são decisões registradas e por isso não estão nas ADRs. A ordem é de impacto estimado.

| # | Risco | Evidência | Impacto |
|---|---|---|---|
| R1 | **Consultas sem contexto de clínica não são filtradas.** O `TenantScope` só aplica `where tenant_id` quando há clínica no contexto. Jobs e comandos rodam sem contexto: o job de lembrete carrega o agendamento só pelo id, e `pacientes:criptografar` usa `DB::table` sobre todas as clínicas. A ata de 2022 previa `tenant_id` no payload dos jobs, e o código não faz isso. `tenant_id` também é `nullable` nas tabelas de clínica. | `app/Tenancy/TenantScope.php`, `app/Jobs/EnviarLembreteAgendamento.php`, migration de 2022-06-09; [ADR-015](adrs/ADR-015-schema-unico-com-tenant-id-e-escopo-global.md) | Vazamento entre clínicas se um código novo de fila ou comando esquecer o filtro explícito |
| R2 | **Papéis não são verificados.** `users.papel` (admin, recepcao, profissional) existe, mas nenhuma rota, policy ou view o checa. Qualquer usuário da clínica vê notas clínicas e anexos e altera status. | `app/Models/User.php`; ausência de `can`, `Gate` ou policy em `app/` e `routes/` | Acesso a dado de saúde além do necessário (LGPD) |
| R3 | **Tokens da API sem expiração.** `config/sanctum.php` tem `expiration => null`, e nada preenche `expires_at`. | [ADR-010](adrs/ADR-010-autenticacao-do-app-com-tokens-opacos-do-sanctum.md) | Token de um celular perdido vale até ser revogado manualmente |
| R4 | **Login do painel sem limitação de tentativas.** O grupo `web` e o `LoginController` não usam `throttle`. | `app/Http/Kernel.php`, `routes/web.php` | Força bruta de senha da equipe |
| R5 | **Redis concentra fila, cache, sessão e a trava de duplicidade.** | [ADR-013](adrs/ADR-013-sessao-e-cache-no-redis.md) | Uma falha derruba o login do painel e os lembretes ao mesmo tempo |
| R6 | **Lembrete duplicado em falha parcial.** `lembrete_enviado_em` só é gravado depois do envio. Se o provedor aceitar a mensagem e o job morrer por timeout antes de gravar, a nova tentativa reenvia. Foi o que aconteceu em 2024-03-11. A trava `Cache::add` expira em 1 hora. | `app/Jobs/EnviarLembreteAgendamento.php`; #arquitetura, 2024-03-12; [ADR-007](adrs/ADR-007-fila-redis-com-worker-dedicado-para-lembretes.md) | Mensagens repetidas e custo de SMS |
| R7 | **Feriados móveis desatualizados.** A lista `moveis` de `config/feriados.php` termina em 2020-06-11 (último ajuste em `9a30a65`). Carnaval, Sexta-feira Santa e Corpus Christi a partir de 2021 não bloqueiam a agenda. | `config/feriados.php` | Horários oferecidos em feriado, no painel e no app |
| R8 | **Infraestrutura e pipeline fora do repositório.** RDS, ElastiCache, bucket, balanceador, serviço de computação e pipeline não estão versionados. Ações do postmortem (pausar o worker em deploy, alerta no Sentry) não são verificáveis. | [ADR-011](adrs/ADR-011-migracao-da-producao-para-a-aws.md); postmortem | Conhecimento concentrado e difícil de reconstruir, o mesmo problema que motivou este trabalho |
| R9 | **Criação de clínica nova sem caminho no código.** `tenants:criar` foi removido em `827b1b7`, e não há comando nem tela que o substitua. | `827b1b7`; [ADR-015](adrs/ADR-015-schema-unico-com-tenant-id-e-escopo-global.md) | Onboarding manual, sujeito a erro (por exemplo, `tenant_id` nulo) |
| R10 | **Chaves de criptografia.** A perda da `APP_KEY` torna `cpf` e `notas_clinicas` ilegíveis. Trocar a `APP_KEY` sem reprocessar quebra a leitura. A mesma `CPF_HASH_KEY` serve todas as clínicas, então o mesmo CPF tem o mesmo hash em clínicas diferentes. O `.env.example` traz chaves fixas de desenvolvimento. | [ADR-014](adrs/ADR-014-criptografia-de-cpf-e-notas-clinicas-por-campo.md); `.env.example` | Perda de dados sensíveis ou correlação entre clínicas |
| R11 | **Health check superficial.** `/health` responde ok sem testar banco, Redis ou S3. | `routes/web.php` | O balanceador pode manter no ar uma instância sem acesso às dependências |
| R12 | **URL de anexo transferível.** A URL pré-assinada vale 10 minutos para quem a tiver. | `app/Anexos/ArmazenamentoAnexos.php`; [ADR-012](adrs/ADR-012-anexos-no-s3-com-url-pre-assinada.md) | Exposição de exame se a URL for compartilhada ou ficar em log ou histórico |
| R13 | **Lista de espera não avisa o paciente.** O listener só grava `avisado_em` e escreve no log. Nenhuma mensagem é enviada. | `app/Listeners/AvisarListaEspera.php` | A equipe pode supor que o paciente foi notificado |
| R14 | **Aceite de WhatsApp só pelo painel.** A API v1 não expõe `aceita_whatsapp`. Sobre o app, Beatriz disse "no app entra na próxima versão" (#geral, 2023-09-12). | `routes/api.php`; [ADR-016](adrs/ADR-016-whatsapp-cloud-api-como-canal-principal-com-fallback-sms.md) | Menos pacientes no canal principal, com mais custo de SMS |
| R15 | **Contrato da API fora do repositório.** O contrato da v1 ficou no Postman (#arquitetura, 2021-02-22; link quebrado em 2022-01-19), e o app não está aqui. | [ADR-009](adrs/ADR-009-api-rest-versionada-na-url-dentro-do-monolito.md) | Mudança que quebra versões antigas do app sem ninguém perceber |
| R16 | **Documentação de 2019 desatualizada no repositório.** O `docs/ARQUITETURA.md` descreve schema por clínica, VPS e e-mail. | `docs/ARQUITETURA.md` | Agentes e pessoas novas tratam como vigente o que mudou. Este HLD e as ADRs são a referência atual |
| R17 | **Banco numa única instância RDS**, com manutenções que param o sistema (#arquitetura, 2024-02-07: "uns 10 min de indisponibilidade"). | postmortem; [ADR-011](adrs/ADR-011-migracao-da-producao-para-a-aws.md) | Indisponibilidade total do painel, da API e dos lembretes |
| R18 | **Senha do app criada pela equipe da clínica.** A recepção cadastra a senha do paciente no painel. O paciente não consegue trocá-la nem recuperá-la pela API, e não há rota de redefinição. | `app/Http/Controllers/PacienteController.php`, `routes/api.php`, `7e10085` | A equipe conhece a senha do paciente, e uma senha esquecida depende de atendimento manual |
