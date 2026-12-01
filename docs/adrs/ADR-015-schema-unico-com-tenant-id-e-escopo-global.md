---
status: Accepted
date: 2022-05-20
decision-makers: Rafael Lima (CTO), Marcos Teixeira, Juliana Prado, Thiago Fonseca, Beatriz Nogueira
---

# ADR-015: Schema único com `tenant_id` e escopo global na aplicação

## Metadados

- **Status:** Accepted
- **Data:** 2022-05-20 (ata da reunião sobre o modelo de multi-tenancy, opção d, "Escolhida")
- **Decisores:** Rafael Lima e Marcos Teixeira (autores da proposta), Juliana Prado, Thiago Fonseca, Beatriz Nogueira
- **Relações:**
  - supersedes [ADR-003: Isolamento das clínicas com um schema PostgreSQL por clínica](ADR-003-isolamento-por-schema-postgresql-por-clinica.md)
  - depends on [ADR-014: Criptografia de CPF e notas clínicas em nível de campo](ADR-014-criptografia-de-cpf-e-notas-clinicas-por-campo.md)

## Contexto e problema

Em 2022-04-12 a release 2.14 precisou criar a coluna `convenio`, com índice, em `agendamentos` de todos os schemas de clínica ([ADR-003](ADR-003-isolamento-por-schema-postgresql-por-clinica.md)). O `tenants:migrate` levou cerca de 5h30 para passar pelos 380 schemas. O código novo já estava no ar, e as clínicas ainda não migradas ficaram com erro 500 no painel e no app. O postmortem atribuiu a causa raiz à migration "por schema, em sequência" e ao "código novo publicado antes de todos os schemas estarem migrados". Uma das ações foi "Avaliar o modelo de multi-tenancy (responsável: Rafael)".

Na reunião de 2022-05-20, Rafael listou os dois problemas que qualquer opção precisava resolver:

1. "o tempo de migration cresce com o número de clínicas (hoje 380, a previsão comercial é passar de 600 até o fim de 2023)";
2. "durante o deploy existe um estado misto, com parte das clínicas no schema novo e parte no antigo".

## Fatores de decisão

- Tempo de deploy que não cresça com o número de clínicas.
- Fim do estado misto durante o deploy.
- Não aumentar a carga do banco nem o número de conexões ao RDS.
- Algo que o time saiba operar com segurança.
- Compensar a perda da separação física dos dados sensíveis, como pediu a DPO ([ADR-014](ADR-014-criptografia-de-cpf-e-notas-clinicas-por-campo.md)).

## Opções consideradas

Todas da ata de 2022-05-20:

1. **(a) Manter um schema por clínica e rodar as migrations em paralelo.** No protótipo da Juliana, 8 processos reduziriam 5h30 para perto de 50 minutos.
2. **(b) Um banco por clínica.**
3. **(c) Schema único com Row Level Security (RLS) do PostgreSQL.**
4. **(d) Schema único com coluna `tenant_id` e escopo global na aplicação.**

## Decisão

Opção escolhida: **(d) schema único com `tenant_id` e escopo global.** Motivo registrado na ata: "A migration passa a rodar uma vez só, independentemente do número de clínicas, e o deploy deixa de ter estado misto: ou a tabela tem a coluna nova para todo mundo, ou não tem para ninguém."

Por que as outras foram recusadas (ata):

- **(a):** "Só reduz o tempo; não muda a natureza do problema". O estado misto continuaria, e "índices em tabelas grandes em paralelo podem derrubar o desempenho para todos" (Thiago).
- **(b):** "Piora o problema de migração" e "complica bastante o custo e a gestão de conexões [...] o limite de conexões do RDS já é uma preocupação hoje".
- **(c):** conflita com o pool de conexões, porque "uma requisição [pode] herdar a variável da anterior e enxergar dados de outra clínica". Além disso, "ninguém do time domina RLS". Rafael registrou que a ideia "pode ser revisitada se o time ganhar experiência".

Condição: a unificação só começaria depois da criptografia de campos em produção e dos dados existentes convertidos ([ADR-014](ADR-014-criptografia-de-cpf-e-notas-clinicas-por-campo.md)).

Implementação, conforme o plano da ata:

- `396964c`: trait `BelongsToTenant`, `TenantScope` e `TenantContext`.
- `e75b0d0`: middleware `IdentificarTenant`.
- `08fab1a`: tabelas da clínica no `public` com `tenant_id`.
- `f60eb60`: comando de cópia dos schemas, com contagem por tabela.
- `f61f605`: testes de isolamento entre clínicas.
- Janela de produção num sábado. Thiago, em 2022-06-27: "janela de sábado concluída, contagens batendo em todas as tabelas".
- `827b1b7`: remoção do schema por clínica. Saem `tenants:migrate`, `tenants:criar`, `DefinirSchemaTenant` e `GerenciadorSchemas`.
- `9356b12`: na API, a clínica passa a ser identificada pelo dono do token.
- `d7a7363`: remoção do comando de cópia já executado.

## Consequências

### Positivas

- Deploy com uma migration só (`php artisan migrate`), sem estado misto e sem o `tenants:migrate`.
- Efeito colateral previsto na ata por Thiago: "o número de conexões e o volume de metadados caem, e provavelmente dá para usar uma instância de RDS menor". Em 2023-10-17 Thiago confirmou que "a conta caiu bastante depois disso" (#geral). **Não foi o motivo da decisão** (ver Divergências).
- Os testes automatizados de isolamento ficaram na suíte (`tests/Feature/Tenancy/IsolamentoEntreClinicasTest.php`; testes do middleware em `e5cb391`, 2024).

### Negativas

- O isolamento passa a depender do código da aplicação. A ata já registrava o risco: "uma consulta que fuja do escopo global (SQL cru, `DB::table`, `withoutGlobalScopes`) pode trazer dados de outra clínica". As mitigações combinadas foram testes de isolamento e "revisão obrigatória de qualquer uso de `withoutGlobalScopes` ou `DB::table`".
- Sem separação física, aumenta "o peso dos dados sensíveis em texto claro" (ata). Daí a dependência de [ADR-014](ADR-014-criptografia-de-cpf-e-notas-clinicas-por-campo.md).
- Os pacientes precisaram entrar de novo no app: "Os tokens do app não são copiados" (`f60eb60`).
- Regressão nos lembretes. A reescrita do `lembretes:enfileirar` feita na unificação passou a comparar horários com o `now()` do PostgreSQL, em UTC, contra horários gravados no fuso de Brasília. Os lembretes passaram a sair 3 horas adiantados. Em 2022-11-08, Marcos perguntou "isso veio na reescrita do comando na unificação, em junho?", e Juliana respondeu "veio" (#geral). Corrigido em `81c9949`.

## Divergências entre as fontes

1. **Motivo da unificação: deploy ou custo do RDS.**
   - **Fonte A, ata de 2022-05-20**, redigida por Marcos no dia da decisão. O motivo é o deploy. Sobre economia, a ata diz: "**Não foi motivo da escolha**; Rafael pediu para não vender a mudança internamente como economia, porque o motivo é o deploy." O postmortem de 2022-04-14, que originou a avaliação, também trata só do deploy.
   - **Fonte B, #geral de 2023-10-17**, 17 meses depois. Helena, montando a apresentação para o conselho: "a unificação do banco foi pra economizar no RDS". Thiago: "sim, a conta caiu bastante depois disso".
   - **Fonte adotada: A, a ata.** Ela é contemporânea à decisão e registra as quatro opções com os motivos. Traz a palavra explícita do decisor sobre exatamente esse ponto e já previa a redução de custo como efeito colateral. A fonte B é uma conversa de chat de memória, por alguém que não estava na reunião (Helena não consta entre os participantes). A resposta do Thiago confirma o efeito (a conta caiu), não o motivo. O LEIA-ME de `contexto/` avisa que "as pessoas falam de memória" no chat.
2. **Tenant nos jobs: plano e implementação.** A ata planejou que "os jobs carregam o `tenant_id` no payload". No código, desde `827b1b7`, o job `EnviarLembreteAgendamento` recebe só o id do agendamento e o carrega sem contexto de clínica. O `TenantScope` só filtra quando há clínica no contexto (`app/Tenancy/TenantScope.php`). A fonte adotada para descrever o estado atual é o código. As fontes não explicam a diferença em relação ao plano.
3. **Identificação da clínica na API.** A ata previa identificar a clínica "do token, na API". A primeira implementação (`827b1b7`) usou o header `X-Clinica`, enviado pelo app (`IdentificarTenantPorCabecalho`). Duas semanas depois, `9356b12` ("fix(api): tenant identificado pelo dono do token") alinhou o código à ata e reforçou o teste de isolamento da API.

## Needs Input

- **Needs Input:** resultado do ensaio da migração em cópia do banco de produção (Thiago, previsto para 2022-06-17) e a data exata da janela. O #arquitetura registra só a conclusão, em 2022-06-27.
- **Needs Input:** se o RIPD foi atualizado ("Avisar a Paula para atualizar o RIPD", ata).
- **Needs Input:** como uma clínica nova é criada desde que `tenants:criar` foi removido em `827b1b7`. Não há comando equivalente no HEAD.
- **Needs Input:** por que os jobs não carregam o `tenant_id`, ao contrário do plano (divergência 2).

## Evidências

- **Commits:** `396964c` (2022-06-07, escopo global de tenant nos models), `e75b0d0` (2022-06-08, middleware `IdentificarTenant`), `08fab1a` (2022-06-09, tabelas da clínica no `public` com `tenant_id`), `f60eb60` (2022-06-14, comando para copiar os dados dos schemas), `f61f605` (2022-06-21, testes de isolamento), `827b1b7` (2022-06-28, remove schema por clínica), `9356b12` (2022-07-12, tenant pelo dono do token), `d7a7363` (2022-08-09, remove comandos de migração já executados), `81c9949` (2022-11-08, correção dos lembretes adiantados).
- **Arquivos:** `app/Tenancy/BelongsToTenant.php`, `app/Tenancy/TenantScope.php`, `app/Tenancy/TenantContext.php`, `app/Http/Middleware/IdentificarTenant.php`, `database/migrations/2022_06_09_162000_add_tenant_id_to_tabelas_da_clinica.php`, `database/migrations/2022_06_28_113000_remove_schema_from_tenants_table.php`, `app/Console/Commands/UnificarSchemas.php` e `app/Http/Middleware/IdentificarTenantPorCabecalho.php` (só no histórico), `app/Jobs/EnviarLembreteAgendamento.php`, `tests/Feature/Tenancy/IsolamentoEntreClinicasTest.php`.
- **Rastros:** `contexto/atas/2022-05-20-reuniao-tenancy.md`, `docs/postmortems/2022-04-12-deploy-travado.md`, `contexto/emails/2022-05-03-dpo-criptografia.md`, `contexto/slack/arquitetura.md` (2022-04-12, 2022-05-20, 2022-06-27), `contexto/slack/geral.md` (2022-11-08, 2023-10-17), `contexto/LEIA-ME.md`.
