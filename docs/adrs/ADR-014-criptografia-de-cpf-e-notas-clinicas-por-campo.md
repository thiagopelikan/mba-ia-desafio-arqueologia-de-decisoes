---
status: Accepted
date: 2022-05-04
decision-makers: Rafael Lima (CTO), com orientação de Paula Mendes (DPO, consultoria externa)
---

# ADR-014: Criptografia de CPF e notas clínicas em nível de campo, com hash com chave para a busca por CPF

## Metadados

- **Status:** Accepted
- **Data:** 2022-05-04 (resposta de Rafael Lima à DPO: "Vamos fazer a criptografia de CPF e notas clínicas antes de qualquer unificação, com o hash para a busca por CPF do jeito que você descreveu")
- **Decisores:** Rafael Lima, seguindo a orientação de Paula Mendes (DPO); Helena Duarte em cópia
- **Relações:** nenhuma relação de saída

## Contexto e problema

Depois do deploy travado de 2022-04-12, o time passou a avaliar a saída do schema por clínica ([ADR-003](ADR-003-isolamento-por-schema-postgresql-por-clinica.md)) para uma base unificada. Rafael e Helena consultaram a DPO. A resposta dela, em 2022-05-03, diz que unificar "não é proibido, mas muda o nível de proteção que hoje vem 'de graça' pela separação". Sem a separação física, qualquer pessoa ou rotina com acesso ao banco, ou "uma consulta mal escrita que traga registros de outra clínica, enxerga os dados em texto claro".

## Fatores de decisão

- Notas clínicas são dado de saúde, portanto sensível. CPF é dado pessoal identificador (e-mail da DPO, item 1).
- A criptografia de disco do banco não protege contra acesso pela aplicação nem contra consultas (item 2).
- "a recepção busca paciente por CPF o tempo todo" (item 3).
- A chave do hash deve ficar "separada do banco, como a chave de criptografia" (item 3).

## Opções consideradas

1. **Confiar na criptografia em repouso do banco gerenciado**, já ativa no RDS.
2. **Criptografar CPF e notas clínicas na aplicação, campo a campo, e guardar ao lado do CPF um hash com chave para a busca.**
3. **Unificar primeiro e "criptografar depois"**, ou as duas coisas ao mesmo tempo.

## Decisão

Opção escolhida: **2. Criptografia por campo, com hash com chave para a busca, antes de qualquer unificação.**

- **Opção 1:** recusada pela DPO: "A criptografia em repouso do banco gerenciado não basta." Ela "protege contra outro tipo de risco (alguém levar o disco ou um backup)".
- **Opção 3:** recusada pela DPO: "Não recomendo fazer as duas coisas ao mesmo tempo nem 'criptografar depois'."
- **Aceite:** Rafael respondeu em 2022-05-04 e encaminhou ao time: "CPF e notas clínicas criptografados campo a campo + hash do CPF para busca, e só depois disso a gente mexe na estrutura do banco".

No código:

- `1be1d22` aplica o cast `encrypted` do Laravel a `Paciente::cpf` e `Agendamento::notas_clinicas`, e muda a coluna `cpf` para `text`.
- `98ff77d` cria `app/Criptografia/HashCpf.php` (HMAC-SHA256 dos dígitos com `CPF_HASH_KEY`) e a coluna `pacientes.cpf_hash`, preenchida automaticamente ao salvar. A busca por CPF passa a usar o hash. A checagem de CPF duplicado pelo hash, no cadastro, só entrou na unificação (`827b1b7`).
- `1896d92` cria o comando `pacientes:criptografar` para converter os dados existentes.
- `0b019de` adiciona os testes.

A ata de 2022-05-20 registra que "os casts e o `cpf_hash` já estão em produção desde 17/05".

## Consequências

### Positivas

- Quem lê a tabela diretamente vê só o texto cifrado de `cpf` e `notas_clinicas`.
- A busca por CPF continua funcionando, por igualdade do hash (`PacienteController::busca`).
- Cumpriu a condição que a ata de 2022-05-20 pôs para a unificação dos schemas ([ADR-015](ADR-015-schema-unico-com-tenant-id-e-escopo-global.md)).

### Negativas

- "o CPF criptografado não pode ser pesquisado diretamente" (DPO). A busca passou a ser só pelo número completo, via hash, sem busca por trecho (`PacienteController::busca`).
- A aplicação passa a depender de duas chaves guardadas fora do banco, como pediu a DPO: a `APP_KEY`, usada pelo cast `encrypted`, e a `CPF_HASH_KEY` (`config/app.php`, `.env.example`).
- Os dados existentes precisaram de conversão por um comando à parte (`pacientes:criptografar`), rodado em todos os schemas antes da unificação (ata de 2022-05-20).

## Needs Input

- **Needs Input:** a ata de 2022-05-20 dá à Juliana, até 2022-05-27, a tarefa de "confirmar a conversão dos dados existentes (`cpf` e `notas_clinicas`) em todos os schemas". Nenhuma fonte registra o resultado.
- **Needs Input:** onde as chaves (`APP_KEY` e `CPF_HASH_KEY`) ficam em produção e se há política de rotação.
- **Needs Input:** por que outros dados pessoais do paciente, como telefone, e-mail e data de nascimento, ficaram fora da criptografia. A DPO pediu só CPF e notas clínicas, e as fontes não dizem se os demais foram avaliados.
- **Needs Input:** se o RIPD foi atualizado pela DPO, como ela ofereceu no e-mail.
- **Needs Input:** se foram adotadas as outras recomendações da DPO que não aparecem no repositório, como "restringir quem tem acesso direto ao banco de produção e manter esse acesso registrado".

## Evidências

- **Commits:** `1be1d22` (2022-05-10, criptografia de CPF e notas clínicas), `98ff77d` (2022-05-12, busca de paciente por CPF com hash), `1896d92` (2022-05-17, comando para criptografar dados existentes), `0b019de` (2022-05-24, testes de criptografia e busca por CPF), `827b1b7` (2022-06-28, checagem de CPF duplicado pelo hash).
- **Arquivos:** `app/Models/Paciente.php`, `app/Models/Agendamento.php`, `app/Criptografia/HashCpf.php`, `app/Http/Controllers/PacienteController.php`, `app/Console/Commands/CriptografarDadosPacientes.php`, `config/app.php`, `database/migrations/2022_05_10_142000_altera_cpf_para_text_em_pacientes.php`, `database/migrations/2022_05_12_110000_add_cpf_hash_to_pacientes_table.php`, `tests/Feature/CriptografiaTest.php`, `tests/Unit/HashCpfTest.php`.
- **Rastros:** `contexto/emails/2022-05-03-dpo-criptografia.md` (e-mail da DPO de 2022-05-03, resposta e encaminhamento de 2022-05-04), `contexto/atas/2022-05-20-reuniao-tenancy.md` (Condição para a migração).
