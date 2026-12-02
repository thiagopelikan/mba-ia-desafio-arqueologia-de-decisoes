# Decisões arquiteturais da Horalis (ADRs)

Porta de entrada das decisões que moldaram a Horalis de 2019 a 2025, reconstruídas a partir do código, do histórico do git e dos rastros (`contexto/`, `docs/ARQUITETURA.md` e `docs/postmortems/`). Nenhuma delas foi registrada como decisão na época. Cada ADR abaixo cita os commits, os arquivos e os rastros em que se apoia.

**Antes de usar estas ADRs como contexto (pessoas ou agentes de IA):**

- **Vigente** é o que está como `Accepted`. O que está como `Superseded` descreve como o sistema **era**, não como **é**. O retrato atual está em [`docs/HLD.md`](../HLD.md).
- **Needs Input** marca uma pergunta que as fontes não respondem, geralmente o porquê ou as alternativas. Não é para ser preenchido por dedução.
- A **data** de cada ADR é a da decisão. Ela coincide com um commit ou um rastro citado na própria ADR.
- Formato MADR, em português. Status e relações usam os termos do curso: `supersedes`, `superseded by`, `amends`, `amended by`, `depends on` e `relates to`.

## Linha do tempo

| Nº | Título | Status | Data | Relações |
|---|---|---|---|---|
| 001 | [Monólito Laravel com telas Blade renderizadas no servidor](ADR-001-monolito-laravel-com-blade-renderizado-no-servidor.md) | Accepted | 2019-04-01 | — |
| 002 | [PostgreSQL como banco de dados](ADR-002-postgresql-como-banco-de-dados.md) | Accepted | 2019-04-01 | — |
| 003 | [Isolamento das clínicas com um schema PostgreSQL por clínica](ADR-003-isolamento-por-schema-postgresql-por-clinica.md) | Superseded | 2019-04-02 | superseded by 015; depends on 002 |
| 004 | [Hospedagem de produção em uma VPS única](ADR-004-hospedagem-em-uma-vps-unica.md) | Superseded | 2019-04-02 | superseded by 011 |
| 005 | [Lembretes enviados de forma síncrona por comando agendado no cron](ADR-005-lembretes-sincronos-por-comando-agendado-no-cron.md) | Superseded | 2019-06-03 | superseded by 007 |
| 006 | [Anexos armazenados no disco local do servidor](ADR-006-anexos-no-disco-local-do-servidor.md) | Superseded | 2019-06-07 | superseded by 012 |
| 007 | [Fila Redis com worker dedicado para o envio dos lembretes](ADR-007-fila-redis-com-worker-dedicado-para-lembretes.md) | Accepted | 2020-02-12 | supersedes 005; relates to 011 |
| 008 | [Lembretes por SMS via Twilio, atrás de uma interface de canal](ADR-008-sms-via-twilio-atras-da-interface-canal-lembrete.md) | Accepted | 2020-03-10 | amended by 016; depends on 007; relates to 005 |
| 009 | [API REST versionada na URL (`/api/v1`), dentro do monólito](ADR-009-api-rest-versionada-na-url-dentro-do-monolito.md) | Accepted | 2021-02-17 | depends on 001 |
| 010 | [Autenticação do app com tokens opacos do Laravel Sanctum](ADR-010-autenticacao-do-app-com-tokens-opacos-do-sanctum.md) | Accepted | 2021-02-17 | depends on 009; relates to 015 |
| 011 | [Migração da produção da VPS para a AWS](ADR-011-migracao-da-producao-para-a-aws.md) | Accepted | 2021-06-07 | supersedes 004 |
| 012 | [Anexos no S3 privado, com download por URL pré-assinada](ADR-012-anexos-no-s3-com-url-pre-assinada.md) | Accepted | 2021-08-10 | supersedes 006; depends on 011 |
| 013 | [Sessão e cache no Redis compartilhado entre as instâncias](ADR-013-sessao-e-cache-no-redis.md) | Accepted | 2021-08-10 | depends on 011, 007; relates to 012 |
| 014 | [Criptografia de CPF e notas clínicas em nível de campo](ADR-014-criptografia-de-cpf-e-notas-clinicas-por-campo.md) | Accepted | 2022-05-04 | — |
| 015 | [Schema único com `tenant_id` e escopo global na aplicação](ADR-015-schema-unico-com-tenant-id-e-escopo-global.md) | Accepted | 2022-05-20 | supersedes 003; depends on 014 |
| 016 | [WhatsApp (Cloud API da Meta) como canal principal, com fallback para SMS](ADR-016-whatsapp-cloud-api-como-canal-principal-com-fallback-sms.md) | Accepted | 2023-09-12 | amends 008 |

A coluna "Relações" mostra o que está declarado nos metadados de cada ADR. Dependências aparecem só na ADR dependente. Substituição e emenda aparecem nas duas ADRs do par.

As decisões de 2024 e 2025 que estão no histórico foram avaliadas, e nenhuma passou na regra dos 3 Es. Elas estão na lista de descartes abaixo.

## Grafo de relações

As decisões estão agrupadas por linha de evolução. Dentro de cada grupo, as mais antigas ficam à esquerda e as mais recentes à direita. Cada caixa traz a data e o status, e as cinza são decisões substituídas. As setas cheias são `supersedes` e `amends`. As tracejadas são `depends on` e `relates to`. Há uma seta por par, no sentido em que a relação está declarada nos metadados.

```mermaid
flowchart RL
    subgraph ESTADO["Estado fora das instâncias"]
        ADR006["ADR-006<br/>Anexos em disco local<br/>2019-06-07 · Superseded"]
        ADR012["ADR-012<br/>Anexos no S3<br/>2021-08-10 · Accepted"]
        ADR013["ADR-013<br/>Sessão e cache no Redis<br/>2021-08-10 · Accepted"]
    end
    subgraph INFRA["Hospedagem"]
        ADR004["ADR-004<br/>VPS única<br/>2019-04-02 · Superseded"]
        ADR011["ADR-011<br/>Migração para a AWS<br/>2021-06-07 · Accepted"]
    end
    subgraph LEM["Lembretes"]
        ADR005["ADR-005<br/>Lembretes síncronos no cron<br/>2019-06-03 · Superseded"]
        ADR007["ADR-007<br/>Fila Redis + worker<br/>2020-02-12 · Accepted"]
        ADR008["ADR-008<br/>SMS Twilio + CanalLembrete<br/>2020-03-10 · Accepted"]
        ADR016["ADR-016<br/>WhatsApp + fallback SMS<br/>2023-09-12 · Accepted"]
    end
    subgraph TEN["Isolamento das clínicas e dados sensíveis"]
        ADR003["ADR-003<br/>Schema por clínica<br/>2019-04-02 · Superseded"]
        ADR014["ADR-014<br/>Criptografia por campo<br/>2022-05-04 · Accepted"]
        ADR015["ADR-015<br/>Schema único + tenant_id<br/>2022-05-20 · Accepted"]
    end
    subgraph API["API do app do paciente"]
        ADR009["ADR-009<br/>API REST /api/v1<br/>2021-02-17 · Accepted"]
        ADR010["ADR-010<br/>Sanctum<br/>2021-02-17 · Accepted"]
    end
    subgraph BASE["Base da aplicação"]
        ADR001["ADR-001<br/>Monólito Laravel + Blade<br/>2019-04-01 · Accepted"]
        ADR002["ADR-002<br/>PostgreSQL<br/>2019-04-01 · Accepted"]
    end

    ADR007 -->|supersedes| ADR005
    ADR011 -->|supersedes| ADR004
    ADR012 -->|supersedes| ADR006
    ADR015 -->|supersedes| ADR003
    ADR016 -->|amends| ADR008
    ADR003 -.->|depends on| ADR002
    ADR008 -.->|depends on| ADR007
    ADR009 -.->|depends on| ADR001
    ADR010 -.->|depends on| ADR009
    ADR012 -.->|depends on| ADR011
    ADR013 -.->|depends on| ADR011
    ADR013 -.->|depends on| ADR007
    ADR015 -.->|depends on| ADR014
    ADR007 -.->|relates to| ADR011
    ADR010 -.->|relates to| ADR015
    ADR013 -.->|relates to| ADR012
    ADR008 -.->|relates to| ADR005

    classDef superseded fill:#e5e5e5,stroke:#8a8a8a,color:#555555
    classDef accepted fill:#e8f3ec,stroke:#2f7d4f,color:#1b3d29
    class ADR003,ADR004,ADR005,ADR006 superseded
    class ADR001,ADR002,ADR007,ADR008,ADR009,ADR010,ADR011,ADR012,ADR013,ADR014,ADR015,ADR016 accepted
```

### As quatro linhas de evolução

- **Isolamento das clínicas:** [003](ADR-003-isolamento-por-schema-postgresql-por-clinica.md) (schema por clínica, 2019) foi substituída por [015](ADR-015-schema-unico-com-tenant-id-e-escopo-global.md) (schema único com `tenant_id`, 2022). A 015 só pôde começar depois de [014](ADR-014-criptografia-de-cpf-e-notas-clinicas-por-campo.md) (criptografia por campo), por exigência da DPO.
- **Infraestrutura:** [004](ADR-004-hospedagem-em-uma-vps-unica.md) (VPS) foi substituída por [011](ADR-011-migracao-da-producao-para-a-aws.md) (AWS). A segunda instância na AWS expôs o estado local, e daí vieram [012](ADR-012-anexos-no-s3-com-url-pre-assinada.md) (o S3, que substitui o disco local de [006](ADR-006-anexos-no-disco-local-do-servidor.md)) e [013](ADR-013-sessao-e-cache-no-redis.md) (sessão no Redis).
- **Lembretes, mecanismo:** [005](ADR-005-lembretes-sincronos-por-comando-agendado-no-cron.md) (envio síncrono no cron) foi substituída por [007](ADR-007-fila-redis-com-worker-dedicado-para-lembretes.md) (fila Redis com worker).
- **Lembretes, canal:** o e-mail do MVP deu lugar a [008](ADR-008-sms-via-twilio-atras-da-interface-canal-lembrete.md) (SMS atrás de `CanalLembrete`), emendada por [016](ADR-016-whatsapp-cloud-api-como-canal-principal-com-fallback-sms.md) (WhatsApp primeiro, SMS como fallback).

## Onde as fontes não respondem ou não concordam

| ADR | Divergência registrada | Principais Needs Input |
|---|---|---|
| [001](ADR-001-monolito-laravel-com-blade-renderizado-no-servidor.md) | Data: o commit `92b00f0` (2019-04-01) é anterior à ata que "decide" a stack (2019-04-02) | Quem decidiu antes do kickoff; destino do plano de microsserviço da agenda |
| [002](ADR-002-postgresql-como-banco-de-dados.md) | — | Por que PostgreSQL; alternativas |
| [003](ADR-003-isolamento-por-schema-postgresql-por-clinica.md) | — | "Um banco por clínica" só aparece em 2022 |
| [004](ADR-004-hospedagem-em-uma-vps-unica.md) | — | Por que VPS; alternativas |
| [005](ADR-005-lembretes-sincronos-por-comando-agendado-no-cron.md) | Autoria e data: a Juliana anuncia o lembrete pronto no #arquitetura (2019-06-03), e o commit `2187466` é do Rafael, no dia seguinte. A ADR adota a data da conversa | Alternativas ao envio síncrono em 2019; como o código chegou à `main` |
| [006](ADR-006-anexos-no-disco-local-do-servidor.md) | — | Por que disco local; alternativas |
| [007](ADR-007-fila-redis-com-worker-dedicado-para-lembretes.md) | — | Se o SQS foi reavaliado depois da ida para a AWS |
| [008](ADR-008-sms-via-twilio-atras-da-interface-canal-lembrete.md) | — | Outros provedores de SMS |
| [009](ADR-009-api-rest-versionada-na-url-dentro-do-monolito.md) | Estilo: o `docs/ARQUITETURA.md` previa GraphQL; o #arquitetura de 2021 e o código são REST | Se GraphQL e uma API separada foram avaliados |
| [010](ADR-010-autenticacao-do-app-com-tokens-opacos-do-sanctum.md) | — | Expiração dos tokens |
| [011](ADR-011-migracao-da-producao-para-a-aws.md) | — | **Por que a AWS**, alternativas, quem e quando decidiu, computação e pipeline |
| [012](ADR-012-anexos-no-s3-com-url-pre-assinada.md) | — | Alternativas ao S3 |
| [013](ADR-013-sessao-e-cache-no-redis.md) | — | Por que o cache também foi para o Redis |
| [014](ADR-014-criptografia-de-cpf-e-notas-clinicas-por-campo.md) | — | Confirmação da conversão, gestão de chaves, outros campos, RIPD, restrição de acesso ao banco |
| [015](ADR-015-schema-unico-com-tenant-id-e-escopo-global.md) | **Motivo: deploy (ata de 2022-05-20) ou economia de RDS (#geral, 2023-10-17).** A ADR adota a ata. Também diverge o plano de `tenant_id` nos jobs | Ensaio, RIPD, criação de clínica nova, `tenant_id` nos jobs |
| [016](ADR-016-whatsapp-cloud-api-como-canal-principal-com-fallback-sms.md) | O piloto de julho e agosto é anterior ao código na `main` (setembro) | Como o piloto rodou; BSPs avaliados; aceite no app |

## Candidatos avaliados que não viraram ADR

Pela regra dos 3 Es, uma decisão vira ADR quando é:

- **estrutural:** afeta componentes, dados, integrações ou a forma de implantar, e é cara de reverter;
- **evidente:** há prova nas fontes de que foi decidida e implementada;
- **estável:** se manteve, não foi experimento nem medida passageira.

Os candidatos abaixo apareceram no histórico ou nos rastros, alguns com discussão longa, e ficaram de fora porque falham em pelo menos um E.

| Candidato | Evidência | E que falha | Por que ficou de fora |
|---|---|---|---|
| Busca de pacientes com Laravel Scout + Meilisearch | `a08461f`, `0494bd3`, `8629f57`; revertidos em `a9de541`, `307e564`, `c99efbb`; #geral de 2023-05-09 a 2023-06-07 | **Estável** | Foi um experimento com prazo. Rafael: "ok, mas é teste. duas semanas e a gente decide". Três semanas depois veio o revert ("não compensou"). Nada ficou na arquitetura. A busca continua no PostgreSQL, como antes. Por isso também não vira ADR `Rejected`: não houve decisão de adotar, só um teste que manteve o que já existia. |
| Troca do php-cs-fixer pelo Pint | `d747518` (2019), `d179407` e `97ab0bf` (2023-01-10); #geral de 2023-01-10 | **Estrutural** | É ferramenta de formatação de código. Não muda componentes, dados, integrações nem o que roda em produção. O commit grande de 120 arquivos é só estilo. |
| Ajuste de `timeout`, `tries` e `backoff` dos jobs | `83763e2`; #arquitetura de 2024-03-12 | **Estrutural** | É parâmetro operacional dentro da decisão de fila. Fica registrado como consequência em [ADR-007](ADR-007-fila-redis-com-worker-dedicado-para-lembretes.md). |
| Correção dos lembretes "3h adiantados" (UTC e horário local) | `81c9949`; #geral de 2022-11-08 | **Estrutural** | É correção de bug, sem alternativas avaliadas. Fica registrada como consequência negativa da reescrita feita em [ADR-015](ADR-015-schema-unico-com-tenant-id-e-escopo-global.md). |
| Upgrades de framework (Laravel 6, 8, 9 e 10; PHP 7.4 a 8.2) | `5f57d55`, `2069974`, `9cae2ef`, `40d1dc9`; #arquitetura de 2023-07-05 ("nada, só dependência") | **Estrutural** | É manutenção dentro da escolha de [ADR-001](ADR-001-monolito-laravel-com-blade-renderizado-no-servidor.md). A arquitetura e o contrato da API não mudam. |
| Versões de PostgreSQL e Redis no compose (13, 15, 16; Redis 7) | `ea99585`, `3962b4f`, `c83bd4a` | **Estrutural** | Atualiza a versão sem trocar de tecnologia ([ADR-002](ADR-002-postgresql-como-banco-de-dados.md), [ADR-007](ADR-007-fila-redis-com-worker-dedicado-para-lembretes.md)). |
| Remoção do canal de e-mail dos lembretes | `5b4aca3` (2023-12-05); `16d93d2` | **Estrutural** | Removeu código morto. Desde `16d93d2` a `FabricaDeCanais` só monta `whatsapp` e `sms`, então o `EmailCanal` já não era alcançável. A decisão estrutural é [ADR-016](ADR-016-whatsapp-cloud-api-como-canal-principal-com-fallback-sms.md). |
| Evento `AgendamentoStatusAlterado` e listeners (log de status, lista de espera) | `8aad4ed`, `9c5c3ab`, `3f24942` | **Estrutural** | É mecanismo interno do framework (eventos síncronos) restrito a um model. Não cria componente implantável, não muda dados compartilhados nem integrações, e se desfaz sem efeito fora do código. Nenhum rastro o discute. |
| Extração do serviço de disponibilidade | `e3b2252`, `a09664a`, `8cd4f7d` (2025) | **Estrutural** | É refatoração interna do monólito: uma classe de serviço usada pelo painel e pela API. Não muda containers nem contratos, e nenhuma alternativa foi registrada. |
| Microsserviço da agenda "em 2020" | `docs/ARQUITETURA.md` (Próximos passos), commit `fd9a487` | **Evidente** | Era plano, nunca implementado. Não há commit nem rastro de decisão. Fica como Needs Input em [ADR-001](ADR-001-monolito-laravel-com-blade-renderizado-no-servidor.md). |
| App em React Native consumindo API GraphQL | `docs/ARQUITETURA.md` (Próximos passos), commit `fd9a487` | **Evidente** | GraphQL nunca existiu no código. A decisão tomada de fato foi REST ([ADR-009](ADR-009-api-rest-versionada-na-url-dentro-do-monolito.md)), onde a divergência está registrada. |
| Sentry para captura de erros | `2bc64ae` (2019), `4e03756` (2024) | **Estrutural** | É instrumentação: um SDK, um arquivo de configuração e um DSN no ambiente. Trocá-lo não muda componentes, dados nem fluxos. Aparece no HLD e no C4 como sistema externo de observabilidade, e nenhum rastro registra a escolha. |
| Regras de deploy: sem deploy na sexta, congelamento de fim de ano, deploy depois das 20h | #arquitetura de 2020-02-14, 2020-11-27, 2021-08-13 e 2022-12-15; #geral de 2024-12-13; postmortem (Ações) | **Estrutural** e **Estável** | É processo do time, não estrutura do sistema. A regra do postmortem era explicitamente provisória: "Enquanto a avaliação do modelo de multi-tenancy não for concluída". |
| Versionar o `composer.lock` | `40d1dc9`; #arquitetura de 2023-07-05 | **Estrutural** | É prática de build e repositório. |
| Ambiente de desenvolvimento: entrypoint com migrate e seed, imagens com tag fixa, banco de testes, remoção do Mailhog, gzip no nginx, seed com datas relativas | `eff7ee9`, `989d7cc`, `5bedfc9`, `9ca4b39`, `239b90b`, `d6c4aec` | **Estrutural** | Ferramental de desenvolvimento. Não muda a arquitetura de produção. |
| Push notification para o app do paciente | #arquitetura de 2021-11-03 ("PR de push notification do app? toca só na api") | **Evidente** | Não há commit na `main` nem código de push (FCM ou APNs) no HEAD. O PR citado não deixou rastro no histórico. |
| Fuso e idioma padrão da aplicação (`America/Sao_Paulo`, `pt_BR`) | `9657955` (2019-04-03); `config/app.php` | **Estrutural** | É configuração padrão do framework, sem escolha entre alternativas. O fuso de cada clínica veio depois, na coluna `tenants.timezone`. A convenção de horário local sem fuso, que daí deriva, está descrita no HLD e nas correções de fuso. |
| Login do painel por sessão e papéis (`admin`, `recepcao`, `profissional`) | `4cef92a` (2019-04-08); `docs/ARQUITETURA.md` (Autenticação) | **Estrutural** | É o mecanismo padrão do framework, sem alternativa registrada. O lugar onde a sessão é guardada é que virou decisão ([ADR-013](ADR-013-sessao-e-cache-no-redis.md)). O HLD registra que os papéis não são verificados. |
| Canal de log: arquivo diário e depois `stderr` | `abd9fdd` (2019-08-20), `69b2887` (2021-05-11) | **Estrutural** | É configuração de log. A troca para `stderr` acompanhou a ida para contêineres ([ADR-011](ADR-011-migracao-da-producao-para-a-aws.md)). |
| Evoluções compatíveis da API v1: 409 em conflito, paginação, dados do profissional e do serviço, reagendamento | `7be0a67`, `1cd87ff`, `5da94bb`, `09c6423` | **Estrutural** | São mudanças dentro do contrato, seguindo a regra de versionamento de [ADR-009](ADR-009-api-rest-versionada-na-url-dentro-do-monolito.md). Nenhuma exigiu `/api/v2`. |
| Demais correções de bug: lembrete para confirmados, relatório de faltas, horários da API (fuso, bloqueios, cancelados, data passada) | `c068e49`, `db89af8`, `a00525b`, `0ff7246`, `70931e1`, `9b91cf8` | **Estrutural** | São correções, sem alternativas avaliadas. O `c068e49` corrigiu um filtro de 2019 que deixava os agendamentos confirmados sem lembrete, citado em [ADR-005](ADR-005-lembretes-sincronos-por-comando-agendado-no-cron.md). |
| Branch `main` protegida, revisão de código, convenção de nomes de branch | ata do kickoff de 2019-04-02 (seção 2); #arquitetura de 2021-07-14 | **Estrutural** | É processo do time, não estrutura do sistema. |
| Funcionalidades de negócio: teleconsulta, convênio, lista de espera, relatório de faltas, feriados em arquivo de configuração | `e28ebbc`, `bc6e413`, `7af58ab`, `da7e7f6`, `20ed8e7` | **Estrutural** | São regras e telas de negócio que usam a arquitetura existente sem mudá-la. O convênio (`bc6e413`) foi o gatilho do incidente de 2022, mas a decisão estrutural dali é [ADR-015](ADR-015-schema-unico-com-tenant-id-e-escopo-global.md). |

## Artefatos intermediários

A pasta [`_processo/`](_processo/) guarda a saída bruta do agente de IA usado na fase de mapeamento: [`mapeamento-ia.md`](_processo/mapeamento-ia.md) e [`candidatos-ia.md`](_processo/candidatos-ia.md). Ela foi mantida como registro do processo e **não é fonte**. Os erros encontrados nela e corrigidos nas ADRs estão descritos no [README da raiz](../../README.md#erros-da-ia-que-foram-pegos).
