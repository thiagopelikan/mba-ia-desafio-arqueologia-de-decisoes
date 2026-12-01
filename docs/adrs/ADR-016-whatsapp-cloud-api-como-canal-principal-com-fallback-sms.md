---
status: Accepted
date: 2023-09-12
decision-makers: Rafael Lima (CTO), Juliana Prado, Marcos Teixeira, Beatriz Nogueira
---

# ADR-016: WhatsApp (Cloud API da Meta) como canal principal dos lembretes, com fallback para SMS e aceite do paciente

## Metadados

- **Status:** Accepted
- **Data:** 2023-09-12 (#geral, Rafael: "a partir de hoje o WhatsApp é o canal principal dos lembretes em todas as clínicas. SMS fica de fallback"; mesmo dia do commit `16d93d2`)
- **Decisores:** Rafael Lima, Juliana Prado, Marcos Teixeira, Beatriz Nogueira
- **Relações:**
  - amends [ADR-008: Lembretes por SMS via Twilio, atrás de uma interface de canal](ADR-008-sms-via-twilio-atras-da-interface-canal-lembrete.md)

## Contexto e problema

Desde 2020 as clínicas pediam WhatsApp. Em 2020-03-10 Helena relatou que "muitas pedem WhatsApp", mas na época ele foi adiado por ser "bem burocrático" ([ADR-008](ADR-008-sms-via-twilio-atras-da-interface-canal-lembrete.md)). O SMS virou o canal único, com custo por mensagem. Em 2023 houve um piloto de WhatsApp em 40 clínicas, em julho e agosto. Segundo Rafael, "faltas caíram de 18% pra 11%" (#geral, 2023-09-12).

## Fatores de decisão

- Reduzir faltas. O resultado do piloto foi de 18% para 11%.
- Custo e leitura. Rafael: o SMS "é caro por mensagem e paciente lê muito menos que whatsapp".
- Não pôr mais um intermediário guardando dado de paciente (Juliana).
- Simplicidade de integração. Rafael: "template aprovado no gerenciador da Meta e uma chamada HTTP por lembrete".
- Só enviar WhatsApp a quem aceitou: campo `aceita_whatsapp`.

## Opções consideradas

1. **Ficar só no SMS**, que "funcionava" (pergunta do Thiago em 2023-09-12).
2. **WhatsApp por um BSP** (provedor intermediário), "o caminho mais comum" segundo Thiago.
3. **WhatsApp direto pela Cloud API da Meta**, com SMS como fallback.

## Decisão

Opção escolhida: **3. WhatsApp pela Cloud API da Meta como canal principal, com SMS de fallback.**

- **Opção 1:** recusada. Rafael: "o SMS é o 18% do piloto. é caro por mensagem e paciente lê muito menos que whatsapp".
- **Opção 2:** recusada. Juliana: "olhamos dois BSPs. cobram por mensagem em cima do que a meta já cobra, e seria mais um intermediário guardando dado de paciente".
- **Regra de envio** (Rafael): "o whatsapp só vai pra paciente com `aceita_whatsapp` marcado. sem aceite, ou se a mensagem falhar, sai SMS como antes".

No código:

- `174d1ba` cria `app/Lembretes/Canais/WhatsAppCloud.php`, que envia um template pela Graph API da Meta.
- `e1dc55f` cria o campo de aceite no cadastro do paciente no painel.
- `16d93d2` cria `app/Lembretes/CanalComFallback.php` e `app/Lembretes/FabricaDeCanais.php`. A lista ordenada fica em `config/lembretes.php`: `'canais' => ['whatsapp', 'sms']`. A interface `CanalLembrete` ganha o método `aceita()`.
- `0e38e8f` adiciona os testes do fallback.

O canal único configurado por `LEMBRETES_CANAL` ([ADR-008](ADR-008-sms-via-twilio-atras-da-interface-canal-lembrete.md)) deu lugar a essa cadeia, e o SMS virou fallback.

## Consequências

### Positivas

- Queda de faltas medida no piloto, e Helena pôde divulgar o número "nas clínicas do piloto" (#geral, 2023-09-12).
- A mudança se apoiou na interface de 2020. Marcos: "entrou como mais uma implementação do `CanalLembrete`, com uma cadeia que tenta o whatsapp e cai pro sms. quase não mexemos no job".
- Se um canal falha, o próximo é tentado. Se todos falham, o job lança `FalhaNoEnvioDoLembrete` e volta para a fila conforme as tentativas do [ADR-007](ADR-007-fila-redis-com-worker-dedicado-para-lembretes.md).

### Negativas

- Dependência de um segundo provedor externo, a Meta, e de um template aprovado no gerenciador dela (`WHATSAPP_TEMPLATE`).
- O aceite precisa ser coletado. Beatriz: "o aceite fica no cadastro do paciente no painel. no app entra na próxima versão". No HEAD, a API `/api/v1` não tem campo de aceite.
- A ordem dos canais é a mesma para todas as clínicas (`config/lembretes.php`).
- O canal de e-mail deixou de ser alcançável: a `FabricaDeCanais` só conhece `whatsapp` e `sms`. O código dele foi apagado em 2023-12-05 (`5b4aca3`, "chore: remove canal de e-mail dos lembretes").

## Divergências entre as fontes

- **Piloto anterior ao código.** Segundo o #geral de 2023-09-12, o piloto rodou em 40 clínicas "julho e agosto". No histórico da `main`, porém, o canal de WhatsApp só aparece em 2023-09-05 (`174d1ba`), e o campo de aceite em 2023-09-06 (`e1dc55f`). **Fonte adotada:** a mensagem do Rafael para o fato e o resultado do piloto; o git para o que entrou na `main` e quando. As duas não se contradizem quanto à decisão, mas o histórico não mostra como o piloto rodou (ver Needs Input).

## Needs Input

- **Needs Input:** como o piloto de julho e agosto de 2023 foi executado (branch, deploy separado, outra configuração), já que o código não está na `main` antes de setembro.
- **Needs Input:** quais foram os dois BSPs avaliados e os custos comparados.
- **Needs Input:** se o aceite de WhatsApp chegou ao app ("no app entra na próxima versão").

## Evidências

- **Commits:** `174d1ba` (2023-09-05, canal de WhatsApp pela Cloud API), `e1dc55f` (2023-09-06, opt-in de WhatsApp no cadastro do paciente), `16d93d2` (2023-09-12, WhatsApp como canal principal com fallback para SMS), `0e38e8f` (2023-09-19, testes do fallback), `5b4aca3` (2023-12-05, remove o canal de e-mail).
- **Arquivos:** `app/Lembretes/Canais/WhatsAppCloud.php`, `app/Lembretes/CanalComFallback.php`, `app/Lembretes/FabricaDeCanais.php`, `app/Lembretes/CanalLembrete.php`, `app/Lembretes/FalhaNoEnvioDoLembrete.php`, `config/lembretes.php`, `database/migrations/2023_09_06_104000_add_aceita_whatsapp_to_pacientes_table.php`, `tests/Unit/CanalComFallbackTest.php`, `tests/Feature/Lembretes/EnviarLembreteTest.php`.
- **Rastros:** `contexto/slack/geral.md` (2023-09-12 e 2023-09-13), `contexto/slack/arquitetura.md` (2020-03-10).
