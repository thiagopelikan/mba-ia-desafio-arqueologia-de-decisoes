---
status: Accepted
date: 2021-02-17
decision-makers: Rafael Lima (CTO), Beatriz Nogueira, Juliana Prado
---

# ADR-010: Autenticação do app do paciente com tokens opacos do Laravel Sanctum, um por dispositivo

## Metadados

- **Status:** Accepted
- **Data:** 2021-02-17 (#arquitetura, Rafael: "fechado: REST, /api/v1, Sanctum com um token por dispositivo")
- **Decisores:** Rafael Lima, Beatriz Nogueira, Juliana Prado
- **Relações:**
  - depends on [ADR-009: API REST versionada na URL (/api/v1), dentro do monólito](ADR-009-api-rest-versionada-na-url-dentro-do-monolito.md)
  - relates to [ADR-015: Schema único com `tenant_id` e escopo global na aplicação](ADR-015-schema-unico-com-tenant-id-e-escopo-global.md)

## Contexto e problema

A API do app do paciente ([ADR-009](ADR-009-api-rest-versionada-na-url-dentro-do-monolito.md)) precisava autenticar pacientes, que até então não tinham login no sistema. O painel usa sessão, que não serve para um app móvel. Era preciso escolher o mecanismo de token.

## Fatores de decisão

- Conseguir revogar o acesso. Juliana: "paciente perde o celular, clínica bloqueia o paciente, como derruba o token?".
- Não reinventar sessão. Rafael: "aí a gente reinventa sessão em cima de jwt".
- Menos dependências de terceiros. Beatriz: "é oficial do laravel, menos uma dependência de terceiro".

## Opções consideradas

1. **JWT com a biblioteca jwt-auth (tymon).** Proposta da Beatriz, que usava a biblioteca no emprego anterior.
2. **JWT com lista de bloqueio no cache, ou token curto com refresh.** Variações levantadas pela Beatriz para resolver a revogação.
3. **Laravel Sanctum, com token opaco guardado no banco.**

## Decisão

Opção escolhida: **3. Laravel Sanctum, com um token por dispositivo.**

As opções 1 e 2 foram recusadas pela revogação. Juliana: "jwt stateless é chato de revogar". As variações da opção 2, para Rafael, reinventariam sessão em cima de JWT. Sobre a opção 3, Rafael: "o Sanctum resolve: token opaco guardado no banco, revogar é apagar a linha". Beatriz concordou: "verdade, e é oficial do laravel, menos uma dependência de terceiro. topo Sanctum".

No código (`4381c6b`, `e75f608`): o model `Paciente` é `Authenticatable` com `HasApiTokens`. Os tokens ficam na tabela `personal_access_tokens`. O login, `POST /api/v1/auth/token`, recebe `email`, `senha`, `clinica` (slug) e `dispositivo`, e cria um token com o nome do dispositivo. As rotas protegidas usam `auth:sanctum`. A senha do paciente não é criada pelo app: a recepção a cadastra na ficha do paciente, no painel (`7e10085`, "senha do app na ficha do paciente"). A API não tem cadastro nem troca de senha.

## Consequências

### Positivas

- Revogação simples: o token é uma linha no banco.
- Nenhuma biblioteca de terceiros para autenticação da API: o Sanctum é pacote oficial do Laravel, declarado no `composer.json`.

### Negativas

- Como os tokens ficam no banco, a decisão ficou acoplada ao modelo de multi-tenancy. Em 2021, Beatriz perguntou em qual schema ficaria a tabela, já que "o paciente loga antes de a gente saber a clínica". Rafael: "no schema da clínica. o app manda o slug da clínica no login e no header X-Clinica" (#arquitetura, 2021-02-18; `e75f608`).
- Na unificação dos schemas ([ADR-015](ADR-015-schema-unico-com-tenant-id-e-escopo-global.md)), os tokens não foram copiados. O comando de cópia avisava: "Os tokens do app não são copiados: os pacientes vão precisar entrar de novo" (`f60eb60`). Depois da unificação, a API passou a identificar a clínica pelo dono do token em vez do header `X-Clinica` (`9356b12`).
- O `config/sanctum.php` mantém `'expiration' => null`, então os tokens não expiram por configuração. Ver Needs Input.

## Needs Input

- **Needs Input:** se os tokens deveriam expirar e por quanto tempo. A discussão de 2021 trata só da revogação. A coluna `expires_at` entrou com o upgrade para Laravel 10 (`database/migrations/2023_07_11_140500_add_expires_at_to_personal_access_tokens_table.php`, `40d1dc9`), mas nada no código a preenche nem define `expiration`.

## Evidências

- **Commits:** `4381c6b` (2021-03-02, instala Sanctum), `e75f608` (2021-03-04, login do paciente por token), `7e10085` (2021-04-20, senha do app na ficha do paciente), `f60eb60` (2022-06-14, cópia dos schemas sem os tokens), `9356b12` (2022-07-12, tenant identificado pelo dono do token).
- **Arquivos:** `config/sanctum.php`, `app/Http/Controllers/Api/V1/AuthController.php`, `app/Models/Paciente.php`, `database/migrations/2019_12_14_000001_create_personal_access_tokens_table.php`, `database/migrations/2021_03_04_111500_add_senha_to_pacientes_table.php`, `tests/Feature/Api/AuthTokenTest.php`.
- **Rastros:** `contexto/slack/arquitetura.md` (2021-02-17 e 2021-02-18).
