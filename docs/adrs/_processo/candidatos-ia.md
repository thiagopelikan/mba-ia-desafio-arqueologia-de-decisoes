> **Saída bruta do agente de IA `adr-analyzer` (fase de mapeamento). Não é fonte nem entrega.** Foi mantida como registro do processo e contém erros que foram corrigidos nas ADRs. Exemplos: a data de C10, C15 como ADR `Rejected`, C17 como decisão e o Needs Input de C09. Veja "Erros da IA que foram pegos" no [README da raiz](../../../README.md#erros-da-ia-que-foram-pegos). As ADRs válidas estão em [`docs/adrs/`](../).

# Candidatos a ADR da Horalis (2019 a 2025)

Fase 2 do processo. Cada candidato traz: data e origem da data, commits (hashes copiados do `git log`), arquivos, rastro do motivo (citação literal), alternativas, status provável e relações. "Needs Input" significa que nenhuma fonte responde, e diz o que falta saber. Nada aqui foi preenchido por dedução.

Convenções: "Slack-A" = `contexto/slack/arquitetura.md`; "Slack-G" = `contexto/slack/geral.md`; "ata-2019" = `contexto/atas/2019-04-02-kickoff-tecnico.md`; "ata-2022" = `contexto/atas/2022-05-20-reuniao-tenancy.md`; "email-DPO" = `contexto/emails/2022-05-03-dpo-criptografia.md`; "ARQ" = `docs/ARQUITETURA.md`; "PM" = `docs/postmortems/2022-04-12-deploy-travado.md`.

Resumo, em ordem cronológica de decisão:

| ID | Data | Título | Status provável |
|---|---|---|---|
| C01 | 2019-04-02 | Monólito Laravel com telas em Blade | Accepted |
| C02 | 2019-04-02 | PostgreSQL como banco | Accepted (Needs Input: motivo) |
| C03 | 2019-04-02 | Hospedagem em uma VPS | Superseded por C10 |
| C04 | 2019-04-02 | Um schema Postgres por clínica | Superseded por C14 |
| C05 | 2020-02-12 | Lembretes em fila Redis com worker dedicado | Accepted (emendada em 2024) |
| C06 | 2020-03-10 | Interface `CanalLembrete` para os canais | Accepted |
| C07 | 2020-03-10 | SMS via Twilio | Accepted, emendada por C16 |
| C08 | 2021-02-17 | API REST versionada na URL, dentro do monólito | Accepted |
| C09 | 2021-02-17 | Laravel Sanctum com token por dispositivo | Accepted (emendada por C14) |
| C10 | 2021-06-04 | Migração da VPS para a AWS | Accepted (Needs Input: motivo) |
| C11 | 2021-08-10 | Anexos no S3 com URL pré-assinada | Accepted |
| C12 | 2021-08-10 | Sessão (e cache) no Redis | Accepted |
| C13 | 2022-05-04 | Criptografia de CPF e notas clínicas por campo, com hash para busca | Accepted |
| C14 | 2022-05-20 | Schema único com `tenant_id` e escopo global | Accepted |
| C15 | 2023-06-06 | Busca de pacientes com Scout/Meilisearch | Rejected |
| C16 | 2023-09-12 | WhatsApp (Cloud API direta) como canal principal, SMS de fallback | Accepted |
| C17 | 2023-12-05 | Remoção do canal de e-mail dos lembretes | Accepted (Needs Input: motivo) |

---

## C01. Monólito Laravel com telas renderizadas no servidor (Blade)

- **Data**: 2019-04-02. Origem: ata-2019 ("Decidido: um monólito em PHP com Laravel, com as telas renderizadas no servidor em Blade"). Observação: o commit inicial `c5c258b` é de 2019-04-01, um dia ANTES da ata, e a ata dá a Rafael a tarefa de "criar repositório, projeto Laravel" até 05/04; o histórico não explica a diferença. Usar a ata como data da decisão e `c5c258b`/`92b00f0` como implementação.
- **Commits**: `c5c258b` (2019-04-01, "projeto inicial (laravel 5.8)"), `92b00f0` (2019-04-01, "remove frontend do skeleton, vamos de blade puro"), `5a498bb` (2019-04-04, layout base do painel), `4cef92a` (2019-04-08, login do painel). Upgrades posteriores de versão estão descartados (ver lista de descartes).
- **Arquivos**: `composer.json`, `app/Http/Kernel.php`, `routes/web.php`, `resources/views/layouts/painel.blade.php`, `public/css/painel.css`, `docs/ARQUITETURA.md`.
- **Motivo (rastro)**: ata-2019: "o time (Rafael e Juliana) domina PHP e Laravel e já entregou projetos assim"; "com três meses de prazo, não há espaço para aprender stack nova nem para manter dois projetos (API + front)"; "as telas do MVP são formulários e listagens, sem necessidade de interface muito dinâmica". ARQ: "Não existe front-end separado nem build de JavaScript".
- **Alternativas**: ata-2019: "back-end em Node com uma SPA em React. Descartada porque ninguém do time tem experiência real com essa combinação e o prazo do MVP não comporta a curva de aprendizado"; Rafael: "pode fazer sentido rever no futuro se houver app ou front mais rico".
- **Status provável**: Accepted. O front rico nunca veio: o app do paciente consome a API no mesmo monólito (C08), o painel segue em Blade. Divergência de plano: ARQ (julho de 2019) prevê "App do paciente em React Native, consumindo uma API GraphQL"; o que foi construído é REST (C08).
- **Relações**: relates to C08.

## C02. PostgreSQL como banco de dados

- **Data**: 2019-04-02. Origem: ata-2019 ("Banco: Postgres (o Rafael já deixou configurado)"). Confirmação no código: `docker-compose.yml` do commit `c5c258b` já tem `postgres:11`.
- **Commits**: `c5c258b`. Evolução de versão no compose (não são decisões): `ea99585`, `3962b4f`, `c83bd4a`.
- **Arquivos**: `config/database.php`, `.env.example` (`DB_CONNECTION=pgsql`), `docker-compose.yml`, `docker/Dockerfile` (`pdo_pgsql`).
- **Motivo**: **Needs Input.** A ata só registra a escolha, sem motivo. Falta saber por que Postgres e não MySQL (ou outro), e se algum requisito (schemas para C04, por exemplo) motivou a escolha ou foi consequência dela.
- **Alternativas**: **Needs Input.** Nenhuma fonte registra alternativas ao Postgres em 2019. (Em 2022 a ata-2022 cita RLS do Postgres como opção de tenancy, o que não é alternativa ao banco.)
- **Status provável**: Accepted. A dependência de recursos Postgres é real: `ilike` em `PacienteController@index`, schemas em C04.
- **Relações**: C04 depends on C02; C14 depends on C02.

## C03. Hospedagem de produção em uma VPS única

- **Data**: 2019-04-02. Origem: ata-2019 ("Hospedagem: uma VPS contratada pelo Rafael; ele cuida do servidor e dos backups"; "Envio de e-mail: SMTP do provedor da VPS").
- **Commits**: `48fa4b5` (2019-06-25, script de deploy na VPS: `scripts/deploy.sh`, `scripts/crontab`), `fd9a487` (2019-06-14, ARQ). Removida em `cad4e26` (2021-06-08, "remove script de deploy da vps").
- **Arquivos**: `docs/ARQUITETURA.md` (seção Infraestrutura); arquivos `scripts/*` existem só no histórico.
- **Motivo**: **Needs Input.** Nenhuma fonte diz por que VPS (custo? prazo? preferência do CTO?).
- **Alternativas**: **Needs Input.** Nenhuma registrada.
- **Status provável**: Superseded por C10 (Slack-A 2021-06-07: "a VPS desliga dia 30").
- **Relações**: superseded by C10.

## C04. Um schema Postgres por clínica (`clinica_<slug>`)

- **Data**: 2019-04-02. Origem: ata-2019 ("Decidido: isolamento por um schema por clínica no banco").
- **Commits**: `3b304c1` (2019-05-06, wip tenancy), `7a4da6a` (2019-05-08, "schema por clinica: migrations da clinica separadas e search_path no middleware"), `797ec44` (2019-05-10, comando `tenants:migrate`), `a9fcba1` (2019-05-14), `47031f4` (2019-05-17, `tenants:criar`). Evolução do comando: `6d40f5d` (2019-11-05, progresso), `827eee1` (2020-12-02, segue se um schema falhar), `d2bbdab` (2022-04-20, tempo por schema no log, ação do postmortem). Remoção: `827b1b7` (2022-06-28).
- **Arquivos** (alguns só no histórico): `app/Tenancy/GerenciadorSchemas.php`, `app/Http/Middleware/DefinirSchemaTenant.php`, `app/Console/Commands/TenantsMigrate.php`, `app/Console/Commands/CriarTenant.php`, `database/migrations/tenant/*`; sobrevivem `database/migrations/2019_05_06_140000_create_tenants_table.php` e `2022_06_28_113000_remove_schema_from_tenants_table.php`.
- **Motivo (rastro)**: ata-2019: o advogado "recomendou que os dados de cada clínica fiquem isolados uns dos outros da forma mais forte que for viável, para que um erro de programação não exponha pacientes de uma clínica para outra"; "Com schemas separados, uma consulta esquecida não enxerga outra clínica". ARQ: "Essa foi a orientação do advogado da empresa". As duas fontes concordam.
- **Alternativas**: ata-2019: "banco único com uma coluna `clinica_id` em cada tabela, filtrando por ela nas consultas. Descartada pelo risco de vazamento de dados entre clínicas".
- **Consequências registradas**: PM (2022-04-12): `tenants:migrate` levou ~5h30 em 380 schemas e deixou estado misto com erro 500; Slack-A 2019-05-14 e ata-2019 registram a necessidade de migrar todos os schemas.
- **Status provável**: Superseded por C14.
- **Relações**: supersedes nada; superseded by C14; depends on C02.

## C05. Lembretes em fila Redis com worker dedicado

- **Data**: 2020-02-12. Origem: Slack-A 2020-02-12 10:25 (Rafael: "fechado: redis + worker dedicado").
- **Contexto anterior (não vira ADR própria)**: lembrete síncrono por comando agendado no cron (ata-2019 "Lembretes: comando agendado no cron"; Slack-A 2019-06-03 "por enquanto síncrono mesmo, são 3 clínicas"; commit `2187466`, 2019-06-04). Foi substituído em 8 meses.
- **Commits**: `e4cf1d5` (2020-02-12, redis e worker no compose), `2fb26b9` (2020-02-13, job `EnviarLembreteAgendamento`), `d79772d` (2020-02-17, `lembretes:enviar` vira `lembretes:enfileirar`), `6252025` (2020-02-19, failed_jobs), `8142e75` (2020-02-27, trava `Cache::add` contra duplicado). Emenda: `83763e2` (2024-03-12, timeout/tries/backoff).
- **Arquivos**: `app/Console/Commands/EnfileirarLembretes.php`, `app/Jobs/EnviarLembreteAgendamento.php`, `app/Console/Kernel.php` (`withoutOverlapping`), `config/queue.php`, `docker-compose.yml` (serviços `worker`, `scheduler`), `.env.example`.
- **Motivo (rastro)**: Slack-A 2020-02-11, Marcos: "o `lembretes:enviar` ontem às 18h levou 14 min pra rodar" e "a próxima execução começa antes da anterior acabar e as duas pegam os mesmos agendamentos"; Juliana: "o envio é síncrono, uma conexão smtp por e-mail, e o smtp da VPS fica lento de tarde". Rafael: "então vamos tirar o envio de dentro do comando".
- **Alternativas** (Slack-A 2020-02-12): (1) só `withoutOverlapping` como paliativo: Juliana, "resolve a duplicação, não o tempo" (mantido, junto da fila); (2) fila driver `database`: Rafael, "o worker fica fazendo polling e lock na tabela jobs o tempo todo, isso pesaria no Postgres, que já fica apertado na VPS de tarde" e "a dúvida de em qual schema essa tabela ficaria"; (3) SQS: Rafael, "não vou abrir conta na aws só pra ter fila. se um dia a gente for pra lá a gente revê" (a Horalis foi para a AWS em C10, e a fila continuou em Redis; nenhum rastro de que SQS tenha sido revisto: **Needs Input** se foi reavaliado).
- **Motivo da escolha de Redis em si**: só "sobe um container de redis na VPS" (Marcos) e "redis eu topo, é leve" (Juliana). Não há comparação de custo ou desempenho.
- **Emenda de 2024**: Slack-A 2024-03-12, Thiago: "o job tava com timeout de 120s e 5 tentativas, e o worker com o timeout default de 60s. o worker matava o job antes, ele voltava pra fila, e às vezes o SMS já tinha saído"; ajuste para `$timeout = 30`, `$tries = 3`, `$backoff` 30/120/300 e `--tries=3 --timeout=60`.
- **Status provável**: Accepted. Observação: a ata-2022 previa "jobs carregam o `tenant_id` no payload"; o job do HEAD carrega só `agendamentoId`.
- **Relações**: supersedes o lembrete síncrono de 2019; depends on C02; relates to C06, C12.

## C06. Interface `CanalLembrete` para abstrair os canais de lembrete

- **Data**: 2020-03-10. Origem: Slack-A 2020-03-10 10:24 (Rafael).
- **Commits**: `850b301` (2020-03-10, "interface de canal pros lembretes"), `ecca671` (2020-03-16, config no env), `8e6ba6a` (2020-07-08, canal log). Extensão em `16d93d2` (2023-09-12, `CanalComFallback`, `FabricaDeCanais`).
- **Arquivos**: `app/Lembretes/CanalLembrete.php`, `app/Lembretes/FabricaDeCanais.php`, `app/Lembretes/CanalComFallback.php`, `app/Providers/AppServiceProvider.php`, `config/lembretes.php`.
- **Motivo (rastro)**: Rafael: "o job não chama o Twilio direto. cria uma interface `CanalLembrete` com `enviar($paciente, $mensagem)`, e o e-mail vira só uma implementação dela"; Helena: "e um dia vai ter WhatsApp, deixa preparado". Confirmação posterior, Slack-G 2023-09-12, Juliana: "a interface de 2020 se pagou"; Marcos: "quase não mexemos no job".
- **Alternativas**: **Needs Input.** Nenhuma fonte registra alternativa (por exemplo, chamar o provedor direto do job).
- **Status provável**: Accepted. A escolha do canal começou "por enquanto simples: um canal pra todo mundo, configurado no .env" (Rafael); hoje é lista ordenada com fallback (C16).
- **Relações**: relates to C05, C07, C16, C17.

## C07. SMS via Twilio como canal de lembrete

- **Data**: 2020-03-10. Origem: Slack-A 2020-03-10 10:15 (Rafael: "vamos de SMS").
- **Commits**: `8aad430` (2020-03-12, canal de sms (twilio)), `ecca671` (2020-03-16), `13eb367` (2020-09-09, telefone sem DDD), `4c4d6a8` (2020-05-06, testes).
- **Arquivos**: `app/Lembretes/Canais/SmsTwilio.php`, `app/Lembretes/Telefone.php`, `config/lembretes.php`, `.env.example` (`TWILIO_*`), `composer.json`.
- **Motivo (rastro)**: Helena: "conversei com 6 clínicas essa semana e todas falam a mesma coisa: paciente não lê e-mail"; "a Odonto Vila Mariana mediu, faltas subiram pra 22% em fevereiro". Provedor: Rafael, "provedor externo, não vou inventar nada. olhei o Twilio, API simples e tem número brasileiro".
- **Alternativas**: (1) ficar no e-mail com outro texto/horário (Marcos: "mandar 24h antes e de novo 2h antes"), recusada por Helena ("não é questão de horário") e Rafael ("ficar só no e-mail não resolve as faltas"); (2) WhatsApp, adiado: Juliana, "whatsapp oficial hoje é bem burocrático. sms dá pra fazer rápido"; (3) outros provedores de SMS: **Needs Input** (só consta que Rafael "olhou o Twilio").
- **Status provável**: Accepted, mas com papel emendado por C16 (de canal principal para fallback).
- **Relações**: depends on C05, C06; amended by C16.

## C08. API REST versionada na URL (`/api/v1`), dentro do monólito

- **Data**: 2021-02-17. Origem: Slack-A 2021-02-17 10:30 (Rafael: "fechado: REST, /api/v1, Sanctum com um token por dispositivo").
- **Commits**: `4381c6b` (2021-03-02), `e75f608` (2021-03-04, login do paciente), `c1f87bc` (2021-03-09, horários), `5d1b376` (2021-03-11, agendamentos), `b267361` (2021-03-17, cancelamento), `4f09b9c` (2021-03-23, testes da v1). Em produção em 2021-03-24 (Slack-A).
- **Arquivos**: `routes/api.php`, `app/Http/Controllers/Api/V1/*`, `app/Http/Resources/AgendamentoResource.php`.
- **Motivo (rastro)**: Rafael: "tudo blade. a api mora no mesmo monolito, em routes/api.php"; Beatriz: "app de loja não dá pra forçar atualização, tem paciente que vai ficar meses com a versão velha instalada. então a gente não pode quebrar contrato. se mudar muito, vira /api/v2 e a v1 continua viva".
- **Alternativas**: versão no header (Marcos: "seria mais 'correto'?"), recusada: Beatriz, "na URL é mais fácil de enxergar no log e de rotear. e no app é só a base url". GraphQL: aparece apenas em ARQ ("Próximos passos: App do paciente em React Native, consumindo uma API GraphQL"), sem discussão em nenhum outro rastro; **Needs Input** se GraphQL chegou a ser avaliado em 2021.
- **Divergência entre fontes**: ARQ (2019) planeja GraphQL; Slack-A (2021) decide REST. Prevalece o Slack (decisão posterior, confirmada pelo código).
- **Status provável**: Accepted. Slack-A 2023-08-01: "o app 3.0 continua usando /api/v1, não precisou de v2".
- **Relações**: relates to C01, C09; amended by C14 (identificação do tenant).

## C09. Laravel Sanctum com token opaco por dispositivo

- **Data**: 2021-02-17. Origem: Slack-A 2021-02-17 10:27 a 10:30.
- **Commits**: `4381c6b` (2021-03-02, instala sanctum), `e75f608` (2021-03-04, login por token), `9356b12` (2022-07-12, tenant pelo dono do token).
- **Arquivos**: `config/sanctum.php`, `app/Http/Controllers/Api/V1/AuthController.php`, `app/Models/Paciente.php` (`HasApiTokens`), `database/migrations/2019_12_14_000001_create_personal_access_tokens_table.php`, `database/migrations/2023_07_11_140500_add_expires_at_to_personal_access_tokens_table.php`.
- **Motivo (rastro)**: Rafael: "o Sanctum resolve: token opaco guardado no banco, revogar é apagar a linha"; Beatriz: "é oficial do laravel, menos uma dependência de terceiro".
- **Alternativas**: JWT com `tymon/jwt-auth` (proposta de Beatriz). Recusada: Juliana, "jwt stateless é chato de revogar. paciente perde o celular, clínica bloqueia o paciente, como derruba o token?"; Rafael: "aí a gente reinventa sessão em cima de jwt".
- **Status provável**: Accepted, amended by C14: Slack-A 2021-02-18 colocava a tabela de tokens "no schema da clínica", com slug em `X-Clinica` e `search_path` antes do Sanctum; `827b1b7` introduziu `IdentificarTenantPorCabecalho` (`X-Clinica`) e `9356b12` o removeu em favor do tenant do dono do token (`IdentificarTenant`). O motivo do commit `9356b12` não está em rastro nenhum além do título e do teste `test_paciente_do_app_nao_cancela_agendamento_de_outra_clinica`: **Needs Input** (houve falha de isolamento?). `UnificarSchemas` avisava que "os tokens do app não são copiados: os pacientes vão precisar entrar de novo" (`f60eb60`).
- **Relações**: relates to C08; amended by C14.

## C10. Migração de produção da VPS para a AWS

- **Data**: 2021-06-04 (sexta-feira anterior à mensagem de 2021-06-07 "a migração da VPS pra AWS terminou na sexta"). É a data da CONCLUSÃO; **a data da decisão é Needs Input** (nenhum rastro registra quando ou por quem foi aprovada).
- **Commits** (preparação e consequências no repositório): `69b2887` (2021-05-11, "configuração para rodar atrás do load balancer": `TrustProxies '*'`, `LOG_CHANNEL=stderr`), `cad4e26` (2021-06-08, remove script de deploy, crontab e supervisor da VPS), `d93c79b` (2021-06-15, scheduler em contêiner próprio), `3f8c39d` (2021-06-22, rota `/health`). Segunda instância atrás do balanceador: Slack-A 2021-08-10 (sem commit).
- **Arquivos**: `app/Http/Middleware/TrustProxies.php`, `docker-compose.yml`, `docker/Dockerfile`, `routes/web.php` (`/health`); a infraestrutura em si não está no repositório.
- **Motivo**: **Needs Input.** Slack-A 2021-06-07 (Rafael) só registra: "a migração da VPS pra AWS terminou na sexta. RDS, ElastiCache, aplicação e worker rodando lá". Falta saber: por que sair da VPS (custo, disponibilidade, backups, capacidade?), quais alternativas foram avaliadas (outro provedor, VPS maior), quem decidiu e quando.
- **Alternativas**: **Needs Input.**
- **Fatos corroborados por outros rastros**: PM descreve "Postgres gerenciado na AWS (RDS)", "Redis gerenciado (ElastiCache) para fila e sessões", duas instâncias atrás de balanceador, um contêiner de worker; email-DPO: "o banco na AWS já está com criptografia de disco ativada". Slack-A 2024-02-07: atualização do RDS.
- **Status provável**: Accepted.
- **Relações**: supersedes C03; relates to C11, C12 (múltiplas instâncias exigiram C11 e C12).

## C11. Anexos no S3 com URL pré-assinada temporária

- **Data**: 2021-08-10. Origem: Slack-A 2021-08-10 11:05 (Rafael: "anexos vão pro S3. download por URL pré-assinada (`temporaryUrl`), expirando em poucos minutos. o arquivo nunca fica público").
- **Commits**: `72295a3` (2021-08-10, disco s3 e serviço s3 local no compose), `1eec607` (2021-08-11, anexos no s3 com url temporária), `220dd2e` (2021-08-12, comando `anexos:migrar-para-s3`), `6ac7756` (2021-08-24), `d7a7363` (2022-08-09, remove o comando já executado), `d83fcc2` (2022-09-15, flysystem 3). Decisão original que foi substituída: anexos em disco local (`33e9bfb`, 2019-06-07; ARQ).
- **Arquivos**: `app/Anexos/ArmazenamentoAnexos.php`, `app/Http/Controllers/AnexoController.php`, `config/filesystems.php`, `.env.example`, `docker-compose.yml` (hoje `adobe/s3mock`).
- **Motivo (rastro)**: incidente de 2021-08-10. Juliana: "anexo vai pra storage/app/anexos, disco local do servidor. upload caiu numa instância e o download na outra"; Rafael: "tira a segunda instância por enquanto". Segurança: Thiago, "eu crio o bucket com bloqueio de acesso público e criptografia, e uma role pra aplicação só com put/get nele".
- **Alternativas**: **Needs Input.** Nenhuma registrada (só a retirada temporária da segunda instância, como paliativo). Falta saber se disco compartilhado (NFS/EFS) foi considerado.
- **Status provável**: Accepted.
- **Relações**: depends on C10; relates to C12; supersedes a decisão implícita de 2019 de guardar anexos em disco local.

## C12. Sessão e cache no Redis

- **Data**: 2021-08-10. Origem: Slack-A 2021-08-10 11:06 (Rafael: "no mesmo movimento a sessão vai pro Redis, que a gente já tem no ElastiCache").
- **Commits**: `4e96d46` (2021-08-17, `SESSION_DRIVER=redis` e `CACHE_DRIVER=redis`).
- **Arquivos**: `config/session.php`, `config/cache.php`, `.env.example`.
- **Motivo (rastro)**: Juliana: "sessão também tá em arquivo, storage/framework/sessions. trocou de instância, perdeu a sessão"; Thiago: "gente sendo deslogada do nada".
- **Alternativas**: **Needs Input.** (sticky session no balanceador, sessão em banco: nada registrado.)
- **Detalhe sem motivo**: o commit também troca o cache para Redis; o Slack só fala de sessão. Motivo da troca do cache: **Needs Input** (o cache guarda o lock de `lembretes:enfileirado:*` desde `8142e75`).
- **Status provável**: Accepted.
- **Relações**: depends on C10; relates to C05, C11.

## C13. Criptografia de CPF e notas clínicas por campo, com hash com chave para busca por CPF

- **Data**: 2022-05-04. Origem: email-DPO, resposta de Rafael em 2022-05-04 09:15 ("Vamos fazer a criptografia de CPF e notas clínicas antes de qualquer unificação, com o hash para a busca por CPF do jeito que você descreveu"), após a recomendação da DPO em 2022-05-03. Reafirmada como condição de C14 na ata-2022.
- **Commits**: `1be1d22` (2022-05-10, cast `encrypted` em `cpf` e `notas_clinicas`), `98ff77d` (2022-05-12, `cpf_hash`, busca por CPF), `1896d92` (2022-05-17, comando `pacientes:criptografar`), `0b019de` (2022-05-24, testes).
- **Arquivos**: `app/Models/Paciente.php`, `app/Models/Agendamento.php`, `app/Criptografia/HashCpf.php`, `app/Http/Controllers/PacienteController.php`, `config/app.php` (`cpf_hash_key`), `.env.example` (`CPF_HASH_KEY`), `database/migrations/2022_05_10_142000_altera_cpf_para_text_em_pacientes.php`, `database/migrations/2022_05_12_110000_add_cpf_hash_to_pacientes_table.php`, `app/Console/Commands/CriptografarDadosPacientes.php`, `tests/Feature/CriptografiaTest.php`.
- **Motivo (rastro)**: email-DPO: "o conteúdo das notas clínicas (dado de saúde, portanto sensível) e o CPF dos pacientes devem ser gravados já criptografados pela aplicação, campo a campo"; "A criptografia em repouso do banco gerenciado não basta"; para a busca, "um hash com chave", cuja chave "deve ficar separada do banco".
- **Alternativas**: email-DPO descarta a criptografia de disco do RDS como suficiente ("protege contra outro tipo de risco"); para a busca por CPF, propõe o hash com chave em vez de busca no valor criptografado ("o CPF criptografado não pode ser pesquisado diretamente"). Demais alternativas (cripto no banco, outros campos como telefone/e-mail): **Needs Input.**
- **Lacunas**: gestão da chave (`APP_KEY` e `CPF_HASH_KEY`: onde ficam em produção, rotação): **Needs Input**. Telefone, e-mail e data de nascimento não são criptografados; não há rastro dizendo se isso foi decidido.
- **Divergência menor de datas**: ata-2022 diz que os casts e o `cpf_hash` "já estão em produção desde 17/05"; os commits de casts e hash são de 05-10 e 05-12 e o comando de conversão de 05-17. Não conflita; a data de produção só consta na ata.
- **Status provável**: Accepted.
- **Relações**: C14 depends on C13; relates to C04.

## C14. Schema único com `tenant_id` e escopo global na aplicação

- **Data**: 2022-05-20. Origem: ata-2022 ("(d) Escolhida"). Execução em produção: janela de sábado, Slack-A 2022-06-27 09:10 ("janela de sábado concluída, contagens batendo em todas as tabelas"), isto é, sábado 2022-06-25 por inferência de calendário.
- **Commits**: `396964c` (2022-06-07, trait `BelongsToTenant`, `TenantScope`, `TenantContext`), `e75b0d0` (2022-06-08, middleware `IdentificarTenant`), `08fab1a` (2022-06-09, tabelas no schema `public` com `tenant_id`), `f60eb60` (2022-06-14, `tenancy:unificar-schemas`), `f61f605` (2022-06-21, testes de isolamento), `827b1b7` (2022-06-28, "remove schema por clínica"), `9356b12` (2022-07-12), `d7a7363` (2022-08-09, remove o comando de cópia).
- **Arquivos**: `app/Tenancy/BelongsToTenant.php`, `app/Tenancy/TenantScope.php`, `app/Tenancy/TenantContext.php`, `app/Http/Middleware/IdentificarTenant.php`, `database/migrations/2022_06_09_162000_add_tenant_id_to_tabelas_da_clinica.php`, `database/migrations/2022_06_28_113000_remove_schema_from_tenants_table.php`, `tests/Feature/Tenancy/IsolamentoEntreClinicasTest.php`.
- **Motivo (rastro) e DIVERGÊNCIA**:
  - Versão A (ata-2022, contemporânea): "A migration passa a rodar uma vez só, independentemente do número de clínicas, e o deploy deixa de ter estado misto"; sobre economia: "**Não foi motivo da escolha**; Rafael pediu para não vender a mudança internamente como economia, porque o motivo é o deploy". Origem: PM (ação "Avaliar o modelo de multi-tenancy") e `tenants:migrate` de 5h30 em 380 schemas, com previsão de passar de 600 clínicas.
  - Versão B (Slack-G 2023-10-17, 16 meses depois): Helena: "a unificação do banco foi pra economizar no RDS"; Thiago: "sim, a conta caiu bastante depois disso".
  - Sugestão para a ADR: adotar a versão A (ata e PM, contemporâneos, com o decisor dizendo explicitamente o motivo) e registrar a versão B como relato posterior de um efeito colateral que a própria ata cita ("provavelmente dá para usar uma instância de RDS menor depois da migração").
- **Alternativas** (ata-2022, todas com motivo): (a) manter schema por clínica com migrations em paralelo (protótipo: 5h30 para ~50 min com 8 processos): "Só reduz o tempo; não muda a natureza do problema"; (b) um banco por clínica: "Piora o problema de migração" e a gestão de conexões do RDS; (c) schema único com RLS do Postgres: conflita com o pool de conexões ("risco de uma requisição herdar a variável da anterior") e "ninguém do time domina RLS", podendo ser "revisitada se o time ganhar experiência".
- **Condições e riscos aceitos**: só depois de C13 estar em produção (condição da DPO); testes de isolamento obrigatórios e revisão de `withoutGlobalScopes`/`DB::table`; RIPD a atualizar pela DPO (**Needs Input**: se foi atualizado). Verificado no código: `TenantScope` não filtra quando não há tenant no contexto, e `tenant_id` é `nullable` na migration; a ata não discute isso.
- **Status provável**: Accepted.
- **Relações**: supersedes C04; depends on C13, C02; amends C09 (tenant pelo dono do token) e C08 (identificação do tenant na API).

## C15. Busca de pacientes com Laravel Scout + Meilisearch (rejeitada)

- **Data**: 2023-06-06 (rejeição). A decisão de testar foi 2023-05-09 (Slack-G, Rafael: "ok, mas é teste. duas semanas e a gente decide").
- **Commits**: `a08461f` (2023-05-16, Scout poc), `0494bd3` (2023-05-16, meilisearch no compose), `8629f57` (2023-05-18, indexa pacientes). Reversões: `a9de541`, `307e564`, `c99efbb` (todas 2023-06-06). Slack-G 2023-06-07: container desligado.
- **Arquivos**: `app/Models/Paciente.php`, `app/Http/Controllers/PacienteController.php` (busca por nome continua com `ilike`), `docker-compose.yml`, `composer.json`, `config/scout.php` (removido).
- **Motivo (rastro)**: Início: Marcos: "as clínicas grandes reclamam da busca de pacientes: se a recepção digita o nome com erro ou sem acento não acha". Rejeição: Marcos, "é mais um serviço pra manter (índice, reindexação quando falha, backup, alerta), e pro volume atual a diferença foi pequena"; Thiago: "a maior clínica tem uns 30 mil pacientes. a busca de hoje no banco dá conta". Incidente durante o teste: "o meilisearch reiniciou de madrugada e as atualizações daquela hora se perderam" (2023-05-24).
- **Alternativas**: manter a busca no banco, melhorando o filtro por nome (Thiago). Outras ferramentas de busca: **Needs Input.**
- **Status provável**: Rejected.
- **Relações**: relates to C02; relates to C13 (busca por CPF não usa índice externo).

## C16. WhatsApp (Cloud API da Meta, direta) como canal principal, com SMS de fallback e aceite do paciente

- **Data**: 2023-09-12. Origem: Slack-G 2023-09-12 10:00 (Rafael: "a partir de hoje o WhatsApp é o canal principal dos lembretes em todas as clínicas. SMS fica de fallback").
- **Commits**: `174d1ba` (2023-09-05, canal WhatsApp Cloud), `e1dc55f` (2023-09-06, opt-in `aceita_whatsapp`), `16d93d2` (2023-09-12, fallback), `0e38e8f` (2023-09-19, testes).
- **Arquivos**: `app/Lembretes/Canais/WhatsAppCloud.php`, `app/Lembretes/CanalComFallback.php`, `app/Lembretes/FabricaDeCanais.php`, `config/lembretes.php`, `database/migrations/2023_09_06_104000_add_aceita_whatsapp_to_pacientes_table.php`, `app/Models/Paciente.php`.
- **Motivo (rastro)**: Rafael: "números do piloto (40 clínicas, julho e agosto): faltas caíram de 18% pra 11%"; "o SMS é o 18% do piloto. é caro por mensagem e paciente lê muito menos que whatsapp". Regra: "o whatsapp só vai pra paciente com `aceita_whatsapp` marcado. sem aceite, ou se a mensagem falhar, sai SMS como antes".
- **Alternativas**: (1) ficar só no SMS (pergunta de Thiago; respondida acima); (2) BSP (intermediário): Juliana, "olhamos dois BSPs. cobram por mensagem em cima do que a meta já cobra, e seria mais um intermediário guardando dado de paciente"; Rafael: "a Cloud API direta ficou simples: template aprovado no gerenciador da Meta e uma chamada HTTP por lembrete". Quais BSPs e valores: **Needs Input.**
- **Lacunas**: a decisão de rodar o piloto de WhatsApp em julho/agosto de 2023 e como ele foi configurado não têm rastro nem commit: **Needs Input.** O aceite no app do paciente "entra na próxima versão" (Beatriz); `routes/api.php` e `Api/V1` não têm campo de aceite no HEAD.
- **Status provável**: Accepted.
- **Relações**: amends C07; relates to C06; relates to C17.

## C17. Remoção do canal de e-mail dos lembretes

- **Data**: 2023-12-05. Origem: commit `5b4aca3` (Juliana, "chore: remove canal de e-mail dos lembretes"). Não há rastro textual: a data vem só do git.
- **Commits**: `5b4aca3`. Antes dele, `16d93d2` (2023-09-12) ainda alterava `EmailCanal`.
- **Arquivos**: `app/Lembretes/Canais/EmailCanal.php` (removido), `config/lembretes.php` (`canais` = `['whatsapp','sms']`), `config/mail.php` (sem uso em `app/`).
- **Motivo**: **Needs Input.** Nenhuma fonte explica. Falta saber: se e-mail foi removido por baixo uso ou custo zero de manutenção, e o que acontece com paciente sem telefone (o `aceita()` de `WhatsAppCloud` exige telefone; `SmsTwilio` não foi inspecionado quanto a isso aqui).
- **Alternativas**: **Needs Input.**
- **Status provável**: Accepted. Observação: o e-mail foi o canal original (ata-2019, ARQ) e a primeira implementação de `CanalLembrete` (Slack-A 2020-03-10).
- **Relações**: amends C06 (conjunto de canais); relates to C07, C16.

---

## Candidatos avaliados que NÃO devem virar ADR (regra dos 3 Es)

| Candidato | Hash / rastro | E que falha | Justificativa |
|---|---|---|---|
| Upgrades de versão: Laravel 6/PHP 7.4, Laravel 8/PHP 8.0, Laravel 9/PHP 8.1, Laravel 10/PHP 8.2 | `5f57d55` (2019-12-10), `2069974` (2021-01-12), `9cae2ef` (2022-09-13), `40d1dc9` (2023-07-11) | Estável | Manutenção de C01; cada versão dura 1 a 2 anos. Slack-A 2023-07-05 ("nada, só dependência") confirma que não houve mudança de contrato. |
| Passar a versionar o `composer.lock` | Slack-A 2023-07-05; `40d1dc9` (adicionado no mesmo commit) | Estrutural | Prática de repositório, um arquivo. |
| Lembrete síncrono por cron (`lembretes:enviar`) | ata-2019; `2187466` (2019-06-04); substituído por `d79772d` | Estável | Durou 8 meses; contado como contexto de C05. |
| Ajuste de timeout/tries/backoff do job | `83763e2` (2024-03-12); Slack-A 2024-03-12 | Estrutural | Parâmetros de C05 (granular demais); entra como emenda em C05. |
| php-cs-fixer e depois Pint | `d747518` (2019-04-25), `d179407` e `97ab0bf` (2023-01-10) | Estrutural | Ferramenta de formatação; troca reversível em um dia (Slack-G 2023-01-10). |
| Sentry para erros | `2bc64ae` (2019-09-10) | Estrutural | SDK com um arquivo de config e DSN no env. Sem motivo em rastro. Foi citado no PM como o que detectou o incidente, mas isso não o torna estrutural. |
| Evento `AgendamentoStatusAlterado` e listeners | `8aad4ed` (2022-10-04), `9c5c3ab` (2022-10-06), `3f24942` (2023-11-14) | Estrutural | Um evento e dois listeners, localizado; sem rastro de motivo. Se virar barramento de eventos usado por outros módulos, reavaliar. |
| Lista de espera | `7af58ab`, `9a2bd0e` (2023-08), `3f24942` | Estrutural | Funcionalidade de negócio (regra de negócio, não decisão de arquitetura). |
| Funcionalidades de negócio: convênio, teleconsulta, bloqueios, feriados, status faltou/realizado, validação de CPF, relatório de faltas | `bc6e413` (2022-04-11), `e28ebbc` (2020-03-24), `594b7f2`, `20ed8e7`, `fc66a73`, `3c1ddda`, `da7e7f6` | Estrutural | Modelagem e regras de negócio (nenhuma é escolha de estilo arquitetural). |
| Extração do serviço `Disponibilidade` | `e3b2252` (2025-01-21), `8cd4f7d` (2025-02-18) | Estrutural | Refatoração localizada (dois controllers). Sem rastro de motivo. |
| Correção "lembretes saindo 3h adiantados" (UTC x horário local) | `81c9949` (2022-11-08); Slack-G 2022-11-08 | Estrutural | Correção de bug. A convenção subjacente (`inicio` gravado no horário local da clínica, `Tenant::agora()` com `timezone`) nunca foi decidida em rastro nenhum; se o time quiser registrá-la, seria Needs Input total. |
| Ambiente docker-compose de dev (versões de imagens, entrypoint com migrate/seed, banco de testes, remoção do mailhog, bucket automático no s3 local, gzip no nginx) | `ea99585`, `3962b4f`, `c83bd4a`, `9ca4b39`, `eff7ee9`, `5bedfc9`, `23ac85a`, `989d7cc`, `239b90b` | Estável e Estrutural | Ferramental de desenvolvimento, muda a cada poucos meses. |
| Scheduler em contêiner próprio (`schedule:work`) em vez de crontab | `d93c79b` (2021-06-15) | Evidente | Sem rastro de motivo; consequência de C10. Citada lá. |
| `TrustProxies '*'` atrás de balanceador | `69b2887` (2021-05-11) | Estrutural | Valor de configuração (Red Flag de configuração); citado em C10. |
| Rota `GET /health` | `3f8c39d` (2021-06-22) | Estrutural | Uma rota, um teste. |
| Login por sessão com papéis admin/recepção/profissional | `4cef92a` (2019-04-08); ARQ | Estrutural | Padrão do framework (C01), sem escolha própria registrada. |
| Canal `LogCanal` para dev | `8e6ba6a` (2020-07-08) | Estrutural | Driver de dev, detalhe de C06. |
| Regras de deploy: janela fora do horário comercial, após as 20h, "sexta não" | PM ("só entram em deploys feitos depois das 20h"); Slack-A 2020-11-27, 2021-08-13, 2022-12-15 | Estável | Regra temporária ("Enquanto a avaliação do modelo de multi-tenancy não for concluída") e processo, não estrutura. |
| Branch `main` protegida, revisão por PR | ata-2019 | Estrutural | Processo de equipe. |
| Plano de microsserviço para a agenda "em 2020" | ARQ ("Próximos passos") | Estável | Nunca implementado; não há commit nem rastro posterior. Citado só como divergência do ARQ. |
| Plano de GraphQL para o app | ARQ ("Próximos passos") | Estável | Substituído por C08 antes de qualquer commit; mencionado em C08. |

---

## Resumo

- Candidatos a ADR: **17** (C01 a C17). Status: 14 Accepted (dois já emendados), 2 Superseded (C03 por C10, C04 por C14), 1 Rejected (C15). Isto excede o teto de 16 do desafio; sugestão de corte, se necessário: fundir C11 e C12 (mesmo incidente de 2021-08-10) ou fundir C06 e C07.
- Descartados pela regra dos 3 Es: **21 linhas** na tabela acima.
- Needs Input (total ou parcial):
  - Totais no motivo: C02 (PostgreSQL), C03 (VPS), C10 (AWS: motivo, alternativas e data da decisão), C17 (remoção do e-mail).
  - Parciais (alternativas ou lacunas): C05 (SQS revisto após a AWS? motivo de Redis), C06 (alternativas), C07 (outros provedores de SMS), C08 (GraphQL avaliado?), C09 (motivo de `9356b12`), C11 (alternativas), C12 (alternativas; motivo do cache), C13 (gestão de chaves, demais campos), C14 (RIPD atualizado?), C15 (outras ferramentas), C16 (BSPs avaliados, configuração do piloto).
- Divergência entre fontes: C14 (motivo da unificação: deploy na ata-2022 e no PM, economia de RDS no Slack-G 2023-10-17); C08 (ARQ prevê GraphQL, Slack-A decide REST); C01 (commit inicial de 2019-04-01 anterior à ata de 2019-04-02).
