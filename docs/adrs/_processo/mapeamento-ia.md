> **Saída bruta do agente de IA `adr-analyzer` (fase de mapeamento). Não é fonte nem entrega.** Foi mantida como registro do processo e contém erros que foram corrigidos nas ADRs. Exemplos: a data de C10, C15 como ADR `Rejected`, C17 como decisão e o Needs Input de C09. Veja "Erros da IA que foram pegos" no [README da raiz](../../../README.md#erros-da-ia-que-foram-pegos). As ADRs válidas estão em [`docs/adrs/`](../).

# Mapeamento da arquitetura da Horalis (estado no HEAD)

Fase 1 do processo de reconstrução de ADRs. Tudo abaixo foi conferido no código do HEAD (`989d7cc` é o último commit de código, 2025-11-18; depois dele só entram docs e `contexto/`). Onde o `docs/ARQUITETURA.md` (2019) diverge do código, vale o código; a divergência está em "Notas de contexto".

## Visão geral

- **Produto**: SaaS de agendamento para clínicas (multi-clínica, "tenant" = clínica). Painel web para a equipe (recepção, profissional, admin) e API REST versionada para o app do paciente (o app mobile NÃO está neste repositório).
- **Tipo**: monólito Laravel, 62 arquivos PHP em `app/`, 26 migrations, 19 arquivos `*Test.php`.
- **Linguagem/framework**: PHP `^8.2` (imagem `php:8.2.34-fpm-bookworm`), Laravel `^10.10` (`composer.json`).
- **Front-end**: Blade renderizado no servidor, CSS único em `public/css/painel.css`. Não há `package.json`, nem build de JS (removidos em `92b00f0`).

## Stack tecnológica (HEAD)

| Camada | Tecnologia | Onde se confirma |
|---|---|---|
| Banco | PostgreSQL (compose: `postgres:16.15-alpine`; produção: RDS segundo o postmortem, versão não registrada no repo) | `docker-compose.yml`, `config/database.php`, `.env.example` (`DB_CONNECTION=pgsql`) |
| Cache / sessão / fila | Redis (compose: `redis:7.2.16-alpine`), cliente `predis/predis ^2.2` | `.env.example` (`CACHE_DRIVER`, `SESSION_DRIVER`, `QUEUE_CONNECTION` = redis), `config/queue.php` |
| Armazenamento de anexos | S3 (`league/flysystem-aws-s3-v3 ^3.0`); em dev, `adobe/s3mock:4.7.0` | `config/filesystems.php`, `app/Anexos/ArmazenamentoAnexos.php`, `docker-compose.yml` |
| Autenticação | Sessão Laravel (painel) + `laravel/sanctum ^3.3` (tokens opacos, API) | `config/auth.php`, `config/sanctum.php`, `routes/api.php` |
| Mensageria externa | WhatsApp Cloud API (Meta, HTTP direto via Guzzle/`Http`), SMS Twilio (`SmsTwilio`) | `app/Lembretes/Canais/*`, `config/lembretes.php` |
| Observabilidade | `sentry/sentry-laravel ^4.1`, log em `stderr` | `config/sentry.php`, `.env.example` (`LOG_CHANNEL=stderr`), `GET /health` |
| Servidor web | nginx `1.27.5-alpine` + PHP-FPM | `docker/nginx/default.conf`, `docker-compose.yml` |
| Contêineres | `docker/Dockerfile` (imagem única); serviços `app`, `nginx`, `worker`, `scheduler`, `postgres`, `redis`, `s3` | `docker-compose.yml` |
| Qualidade | Laravel Pint (`pint.json`), PHPUnit 10 (banco `horalis_test`) | `composer.json`, `phpunit.xml` |
| E-mail | `config/mail.php` existe, mas NÃO há uso de `Mail::` em `app/` (canal de e-mail removido em `5b4aca3`) | `grep Mail:: app/` vazio |

Não existe no HEAD: GraphQL, Meilisearch/Scout, Mailhog, scripts de deploy da VPS, `tenants:*`, schemas por clínica. A infraestrutura de produção (AWS: RDS, ElastiCache, bucket S3, balanceador, pipeline de deploy) NÃO está no repositório; só aparece no Slack, no postmortem e no e-mail da DPO.

## Notas de contexto (rastros x código)

**Fontes lidas**: `contexto/LEIA-ME.md`, `contexto/atas/2019-04-02-kickoff-tecnico.md`, `contexto/atas/2022-05-20-reuniao-tenancy.md`, `contexto/emails/2022-05-03-dpo-criptografia.md`, `contexto/slack/arquitetura.md`, `contexto/slack/geral.md`, `docs/ARQUITETURA.md`, `docs/postmortems/2022-04-12-deploy-travado.md`.

`docs/ARQUITETURA.md` (última atualização julho de 2019) está desatualizado em quase tudo:

| ARQUITETURA.md diz | Código / histórico no HEAD |
|---|---|
| Laravel 5.8 | Laravel 10 (`40d1dc9`, 2023-07-11) |
| Um schema Postgres por clínica, `tenants:migrate`, middleware `DefinirSchemaTenant` | Schema único com `tenant_id` + escopo global (`827b1b7`, 2022-06-28) |
| Pacientes não acessam o sistema; só recebem e-mail | API `/api/v1` para app do paciente (2021-03) |
| Lembrete por e-mail, síncrono, `lembretes:enviar` | `lembretes:enfileirar` + job em fila Redis; canais WhatsApp>SMS |
| Anexos em disco local `storage/app/anexos` | S3 com URL temporária (`1eec607`) |
| Sessão em arquivo | Sessão em Redis (`4e96d46`) |
| Produção em uma VPS, `scripts/deploy.sh` | AWS (Slack 2021-06-07); scripts removidos em `cad4e26` |
| "Próximos passos": app React Native com API GraphQL; microsserviço de agenda em 2020 | REST `/api/v1` (Slack 2021-02-17); nenhum microsserviço existe |
| Dev: app, nginx, postgres, mailhog | + redis, worker, scheduler, s3; sem mailhog (`9ca4b39`) |

Divergências entre rastros estão registradas em `candidatos-ia.md` (C14: motivo da unificação do banco).

## Módulos do sistema

### Índice

1. [PAINEL] Painel web (Blade)
2. [API] API REST `/api/v1` para o app do paciente
3. [TENANCY] Multi-tenancy por `tenant_id`
4. [AGENDA] Domínio de agenda (profissionais, serviços, agendamentos, bloqueios, lista de espera)
5. [LEMBRETES] Lembretes (comando, fila, canais)
6. [ANEXOS] Anexos em S3
7. [PRIVACIDADE] Criptografia de campos sensíveis
8. [AUTH] Autenticação e papéis
9. [EVENTOS] Eventos de domínio
10. [INFRA] Contêineres, compose e ambiente

### [PAINEL] Painel web
- **Propósito**: telas da recepção/profissionais (agenda do dia, agendamento, pacientes, profissionais, lista de espera, anexos).
- **Local**: `app/Http/Controllers/*.php` (Agenda, Agendamento, Anexo, Paciente, Profissional, ListaEspera, Auth/Login), `resources/views/**`, `routes/web.php`, `public/css/painel.css`.
- **Tecnologias**: Laravel 10, Blade, middleware `web` (cookies, sessão, CSRF).
- **Dependências**: TENANCY (`tenant` em todas as rotas autenticadas), AGENDA, ANEXOS, AUTH.
- **Padrões**: MVC com controllers finos; sem camada de serviço, exceto `App\Agenda\Disponibilidade`.
- **Escopo**: Médio (~10 controllers/views).

### [API] API do paciente
- **Propósito**: login do paciente, horários livres, listar/criar/cancelar (e reagendar) agendamentos.
- **Local**: `routes/api.php`, `app/Http/Controllers/Api/V1/{Auth,Horario,Agendamento}Controller.php`, `app/Http/Resources/AgendamentoResource.php`.
- **Tecnologias**: REST com versão na URL (`/api/v1`), Sanctum (token por dispositivo, parâmetro `dispositivo`), `throttle:api`.
- **Dependências**: TENANCY (`auth:sanctum` + `tenant`), AGENDA (`Disponibilidade`).
- **Escopo**: Pequeno.
- **Observação**: o login recebe o slug da clínica no corpo (`clinica`), define o contexto de tenant e só então busca o paciente (`AuthController`); as demais rotas usam o tenant do dono do token (`IdentificarTenant`).

### [TENANCY] Multi-tenancy
- **Propósito**: isolar dados de clínicas no mesmo schema.
- **Local**: `app/Tenancy/{BelongsToTenant,TenantScope,TenantContext}.php`, `app/Http/Middleware/IdentificarTenant.php`, `app/Models/Tenant.php`, `tests/Feature/Tenancy/*`.
- **Padrões**: trait `BelongsToTenant` aplica `TenantScope` (filtro `where tenant_id`) e preenche `tenant_id` na criação; `TenantContext` é singleton por requisição (`AppServiceProvider`).
- **Fatos relevantes conferidos no código**: (1) `TenantScope` só filtra se o contexto estiver ativo (`apply()` não faz nada sem tenant); (2) a migration `2022_06_09_162000_add_tenant_id_to_tabelas_da_clinica.php` cria `tenant_id` como `nullable`; (3) `EnviarLembreteAgendamento` carrega só `agendamentoId` (não o `tenant_id`), ao contrário do que a ata de 2022-05-20 planejava; `EnfileirarLembretes` filtra por `tenant_id` explicitamente; (4) `Tenant` tem coluna `timezone` (default `America/Sao_Paulo`) e `agora()`.
- **Escopo**: Pequeno (6 arquivos), impacto transversal (todos os models de clínica).

### [AGENDA] Domínio de agenda
- **Local**: `app/Models/{Agendamento,Paciente,Profissional,Servico,Disponibilidade,Bloqueio,ListaEspera,Anexo}.php`, `app/Agenda/Disponibilidade.php`, `config/feriados.php`, `app/Console/Commands/RelatorioFaltas.php`, `database/migrations/*`.
- **Padrões**: Eloquent ActiveRecord; status do agendamento como constantes (`agendado`, `confirmado`, `cancelado`, `faltou`, `realizado`); cálculo de horários livres extraído em serviço (`e3b2252`, 2025-01-21), usado por painel e API (`8cd4f7d`).
- **Escopo**: Médio.

### [LEMBRETES] Lembretes
- **Fluxo**: `Kernel::schedule` roda `lembretes:enfileirar` a cada 10 min com `withoutOverlapping()`; por tenant, calcula "agora" no fuso da clínica, seleciona agendamentos `agendado`/`confirmado` sem `lembrete_enviado_em` nas próximas 24 h (`config/lembretes.php`), faz `Cache::add` (lock de 1 h) e despacha `EnviarLembreteAgendamento` na fila `notificacoes` (`tries=3`, `timeout=30`, `backoff=[30,120,300]`). O job monta a mensagem e chama `CanalLembrete`.
- **Canais**: interface `CanalLembrete` (`nome`, `aceita`, `enviar`); `FabricaDeCanais` monta `CanalComFallback` com a lista `config('lembretes.canais') = ['whatsapp','sms']`; `WhatsAppCloud` (só se `aceita_whatsapp` e telefone) → `SmsTwilio`; `LogCanal` envolve o canal quando o driver é `log` (dev/teste).
- **Local**: `app/Lembretes/**`, `app/Jobs/EnviarLembreteAgendamento.php`, `app/Console/Commands/EnfileirarLembretes.php`, `app/Console/Kernel.php`, `config/lembretes.php`.
- **Processos**: contêiner `worker` (`queue:work redis --queue=notificacoes,default --tries=3 --timeout=60`) e contêiner `scheduler` (`schedule:work`).
- **Escopo**: Médio.

### [ANEXOS] Anexos
- **Local**: `app/Anexos/ArmazenamentoAnexos.php`, `app/Http/Controllers/AnexoController.php`, `app/Models/Anexo.php`.
- **Padrões**: disco `s3` fixo (`ArmazenamentoAnexos::DISCO`), caminho `tenants/{tenant}/agendamentos/{id}/{uuid}.{ext}`, download por URL temporária de 10 minutos (`VALIDADE_MINUTOS`). Em dev, endpoint público separado (`AWS_PUBLIC_ENDPOINT`).
- **Escopo**: Pequeno.

### [PRIVACIDADE] Criptografia de campos
- **Local**: `app/Models/Paciente.php` (`cpf` com cast `encrypted`), `app/Models/Agendamento.php` (`notas_clinicas` `encrypted`), `app/Criptografia/HashCpf.php` (HMAC-SHA256 com `config('app.cpf_hash_key')` ← `CPF_HASH_KEY`), coluna `pacientes.cpf_hash`, `app/Console/Commands/CriptografarDadosPacientes.php` (`pacientes:criptografar`), `PacienteController@busca`.
- **Escopo**: Pequeno, risco alto (dado de saúde / LGPD).

### [AUTH] Autenticação
- Painel: login por e-mail e senha (`LoginController`), sessão em Redis; papéis em `users.papel` (`admin`, `recepcao`, `profissional`; só `admin` tem método de checagem em `User`).
- API: ver [API]. `Paciente` é `Authenticatable` com `HasApiTokens`.

### [EVENTOS] Eventos de domínio
- `AgendamentoStatusAlterado` → `RegistrarMudancaDeStatus` (log) e `AvisarListaEspera` (marca `avisado_em` e escreve log; não envia mensagem). Registro em `EventServiceProvider`, sem descoberta automática.

### [INFRA] Contêineres e ambiente
- `docker/Dockerfile` (imagem única para app, worker e scheduler), `docker/entrypoint.sh` (espera o Postgres, roda `migrate` e `db:seed` na subida de `php-fpm`), `docker/php/horalis.ini`, `docker/nginx/default.conf`, `docker/postgres/criar-banco-testes.sql`.
- `TrustProxies` com `$proxies = '*'` (atrás de balanceador, `69b2887`).

## Preocupações transversais

- **Infraestrutura de produção fora do repo**: RDS, ElastiCache, bucket S3 (bloqueio de acesso público, criptografia, role com put/get), balanceador com 2+ instâncias, pipeline de deploy: só nos rastros.
- **Isolamento entre clínicas**: dependente de disciplina de código (escopo global + testes em `IsolamentoEntreClinicasTest`); sem barreira no banco.
- **Dados sensíveis**: `cpf` e `notas_clinicas` criptografados na aplicação; disco do RDS criptografado (afirmação da DPO, não verificável no repo).
- **Fuso horário**: `inicio`/`fim` são `dateTime` sem fuso, gravados no horário local da clínica; "agora" é calculado por `Tenant::agora()` (`81c9949`).
