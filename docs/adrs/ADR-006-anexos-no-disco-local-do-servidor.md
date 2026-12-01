---
status: Superseded
date: 2019-06-07
decision-makers: Juliana Prado (autora do commit)
---

# ADR-006: Anexos armazenados no disco local do servidor

## Metadados

- **Status:** Superseded
- **Data:** 2019-06-07 (commit `33e9bfb`, "upload de anexos no agendamento")
- **Decisores:** Juliana Prado (autora do commit). **Needs Input:** se a escolha foi discutida com mais alguém.
- **Relações:**
  - superseded by [ADR-012: Anexos no S3 privado com download por URL pré-assinada](ADR-012-anexos-no-s3-com-url-pre-assinada.md)

## Contexto e problema

Em junho de 2019 a recepção passou a anexar exames e documentos aos agendamentos. Era preciso decidir onde guardar esses arquivos e como entregá-los de volta, sabendo que são documentos de saúde de pacientes.

## Fatores de decisão

- O download precisava passar por controle de acesso. O `docs/ARQUITETURA.md` registra que o download "passa pelo Laravel (`GET /anexos/{id}`), que confere o login antes de entregar o arquivo".
- **Needs Input:** os demais critérios da escolha não estão registrados.

## Opções consideradas

1. **Disco local do servidor**, num disco `anexos` do Laravel, a única opção registrada.
2. **Needs Input:** nenhuma fonte de 2019 registra alternativas, como armazenamento de objetos.

## Decisão

Opção escolhida: **disco local do servidor**.

O commit `33e9bfb` cria no `config/filesystems.php` um disco `anexos` com driver `local`, numa subpasta de `storage/app`. Os arquivos ficam separados por agendamento. O `app/Http/Controllers/AnexoController.php` grava com `store(..., 'anexos')` e entrega com `Storage::disk('anexos')->download(...)` atrás do login. O `docs/ARQUITETURA.md` descreve o mesmo arranjo.

**Needs Input: o porquê.** As fontes descrevem a escolha, mas não o motivo.

## Consequências

### Positivas

- Nenhum serviço externo. O arquivo nunca fica exposto publicamente, porque todo download passa pela aplicação e pela checagem de login (`docs/ARQUITETURA.md`).

### Negativas

- O arquivo fica preso à máquina que recebeu o upload. Em 2021-08-09 a AWS ganhou uma segunda instância da aplicação atrás do balanceador. No dia seguinte, a Clínica Movimento reclamou que "o anexo sumiu": "upload caiu numa instância e o download na outra" (Juliana, #arquitetura, 2021-08-10). A segunda instância teve de ser retirada até a mudança.
- A decisão foi substituída pelo S3 ([ADR-012](ADR-012-anexos-no-s3-com-url-pre-assinada.md)). Cerca de 41 mil arquivos foram copiados com `anexos:migrar-para-s3`, e os arquivos locais foram apagados depois da conferência das contagens (#arquitetura, 2021-08-18 e 2021-08-19). O disco `anexos` saiu do `config/filesystems.php` em `d7a7363`.

## Needs Input

- **Needs Input:** por que disco local e se outra forma de armazenamento chegou a ser considerada em 2019.

## Evidências

- **Commits:** `33e9bfb` (2019-06-07, upload de anexos e disco `anexos`), `1eec607` (2021-08-11, troca para S3), `d7a7363` (2022-08-09, remove o disco `anexos` da configuração).
- **Arquivos:** `config/filesystems.php`, `app/Http/Controllers/AnexoController.php`, `app/Models/Anexo.php`, `database/migrations/2019_06_07_110000_create_anexos_table.php`.
- **Rastros:** `docs/ARQUITETURA.md` (Anexos), `contexto/slack/arquitetura.md` (2021-08-10, 2021-08-18, 2021-08-19).
