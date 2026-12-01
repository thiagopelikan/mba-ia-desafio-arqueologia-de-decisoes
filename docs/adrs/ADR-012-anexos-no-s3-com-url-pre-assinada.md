---
status: Accepted
date: 2021-08-10
decision-makers: Rafael Lima (CTO), Thiago Fonseca, Juliana Prado
---

# ADR-012: Anexos no S3 privado, com download por URL pré-assinada

## Metadados

- **Status:** Accepted
- **Data:** 2021-08-10 (#arquitetura, Rafael: "anexos vão pro S3"; mesmo dia do commit `72295a3`)
- **Decisores:** Rafael Lima, Thiago Fonseca, Juliana Prado
- **Relações:**
  - supersedes [ADR-006: Anexos armazenados no disco local do servidor](ADR-006-anexos-no-disco-local-do-servidor.md)
  - depends on [ADR-011: Migração da produção da VPS para a AWS](ADR-011-migracao-da-producao-para-a-aws.md)

## Contexto e problema

Em 2021-08-09 Thiago subiu "a segunda instância da aplicação atrás do balanceador". No dia seguinte a Clínica Movimento disse que "o anexo sumiu": o exame enviado de manhã dava 404, de forma intermitente. Juliana achou a causa: o anexo ia para o disco local do servidor, e o "upload caiu numa instância e o download na outra" ([ADR-006](ADR-006-anexos-no-disco-local-do-servidor.md)). Rafael mandou tirar a segunda instância "por enquanto".

## Fatores de decisão

- Rodar mais de uma instância da aplicação: o arquivo não pode depender da máquina que recebeu o upload.
- Documento de saúde nunca público. Rafael: "o arquivo nunca fica público".
- Acesso mínimo. Thiago se comprometeu a criar o "bucket com bloqueio de acesso público e criptografia", com uma role da aplicação que só pode gravar e ler objetos nele.

## Opções consideradas

1. **Manter o disco local com uma instância só**, o paliativo adotado na hora ("tira a segunda instância por enquanto").
2. **S3 privado, com download por URL pré-assinada e de validade curta.**

## Decisão

Opção escolhida: **2. S3 privado com URL pré-assinada.**

Rafael (#arquitetura, 2021-08-10): "anexos vão pro S3. download por URL pré-assinada (`temporaryUrl`), expirando em poucos minutos. o arquivo nunca fica público". A opção 1 impedia a escala horizontal e foi usada só até a mudança. O motivo é o incidente que a originou.

No código:

- `72295a3` adiciona o driver S3 do Flysystem (`composer.json`), as variáveis do disco `s3` (`.env.example`) e um serviço S3 local no compose. O disco `s3` já existia na configuração padrão do Laravel. Era MinIO; desde `23ac85a`, o S3Mock da Adobe.
- `1eec607` cria `app/Anexos/ArmazenamentoAnexos.php`. Cada arquivo ganha uma chave formada pelo id da clínica, pelo id do agendamento e por um UUID, e o download (`AnexoController::show`) redireciona para uma URL temporária de 10 minutos (`VALIDADE_MINUTOS = 10`).
- `220dd2e` cria o comando `anexos:migrar-para-s3`, que copiou "uns 41 mil arquivos" (2021-08-18). Juliana apagou os arquivos locais depois de conferir as contagens (2021-08-19).

## Consequências

### Positivas

- "duas instâncias de volta no balanceador" (Thiago, 2021-08-18). Marcos testou "upload e download alternando instância, tudo ok".
- O bucket bloqueia acesso público e o download só acontece por URL assinada de curta duração.
- A aplicação não serve mais o arquivo, só gera a URL.

### Negativas

- O controle de acesso acontece no momento em que a URL é gerada, numa rota autenticada e filtrada pela clínica. Depois disso, a URL vale por 10 minutos para quem a tiver. Antes, todo download passava pela checagem de login do Laravel ([ADR-006](ADR-006-anexos-no-disco-local-do-servidor.md)).
- Dependência de um serviço da AWS e de configuração extra em desenvolvimento: um endpoint público separado (`AWS_PUBLIC_ENDPOINT`) para a URL assinada funcionar no navegador.
- Ajustes depois da troca: o `Content-Type` dos arquivos (`6ac7756`) e a adaptação ao Flysystem 3 no upgrade para Laravel 9 (`d83fcc2`).

## Needs Input

- **Needs Input:** se alternativas como disco compartilhado entre as instâncias ou sessão fixa no balanceador foram consideradas. O registro vai direto do incidente ao S3.

## Evidências

- **Commits:** `72295a3` (2021-08-10, driver S3 e S3 local no compose), `1eec607` (2021-08-11, anexos no S3 com URL temporária), `220dd2e` (2021-08-12, comando de migração para o S3), `6ac7756` (2021-08-24, content-type), `d7a7363` (2022-08-09, remove o comando já executado), `23ac85a` (2025-07-08, bucket criado na subida do S3 local).
- **Arquivos:** `app/Anexos/ArmazenamentoAnexos.php`, `app/Http/Controllers/AnexoController.php`, `config/filesystems.php`, `app/Console/Commands/MigrarAnexosParaS3.php` (só no histórico), `docker-compose.yml`, `.env.example`, `tests/Feature/Painel/AnexoTest.php`.
- **Rastros:** `contexto/slack/arquitetura.md` (2021-08-10 a 2021-08-19).
