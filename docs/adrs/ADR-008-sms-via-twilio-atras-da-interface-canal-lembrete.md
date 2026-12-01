---
status: Accepted
date: 2020-03-10
decision-makers: Rafael Lima (CTO), Helena Duarte (CEO), Marcos Teixeira, Juliana Prado
---

# ADR-008: Lembretes por SMS via Twilio, atrás de uma interface de canal (`CanalLembrete`)

## Metadados

- **Status:** Accepted
- **Data:** 2020-03-10 (#arquitetura, Rafael: "vamos de SMS"; mesmo dia do commit `850b301`)
- **Decisores:** Rafael Lima, Helena Duarte, Marcos Teixeira, Juliana Prado
- **Relações:**
  - amended by [ADR-016: WhatsApp (Cloud API da Meta) como canal principal dos lembretes, com fallback para SMS](ADR-016-whatsapp-cloud-api-como-canal-principal-com-fallback-sms.md)
  - depends on [ADR-007: Fila Redis com worker dedicado para o envio dos lembretes](ADR-007-fila-redis-com-worker-dedicado-para-lembretes.md)
  - relates to [ADR-005: Lembretes enviados de forma síncrona por comando agendado no cron](ADR-005-lembretes-sincronos-por-comando-agendado-no-cron.md)

## Contexto e problema

Até março de 2020 o lembrete saía só por e-mail, o canal do MVP ([ADR-005](ADR-005-lembretes-sincronos-por-comando-agendado-no-cron.md)). A ADR-016 emendou esta decisão: o SMS deixou de ser o canal único e virou fallback do WhatsApp. Helena relatou no #arquitetura em 2020-03-10: "conversei com 6 clínicas essa semana e todas falam a mesma coisa: paciente não lê e-mail". Segundo ela, a Odonto Vila Mariana mediu as faltas, que "subiram pra 22% em fevereiro". As clínicas pediam SMS e, "muitas", WhatsApp.

## Fatores de decisão

- Reduzir faltas. O e-mail não era lido.
- Entregar rápido. Juliana: "sms dá pra fazer rápido".
- Não construir integração própria de telefonia. Rafael: "provedor externo, não vou inventar nada".
- Deixar o caminho aberto para o WhatsApp. Helena: "um dia vai ter WhatsApp, deixa preparado".

## Opções consideradas

1. **Continuar só no e-mail e melhorar texto e horário**, por exemplo "mandar 24h antes e de novo 2h antes" (Marcos).
2. **WhatsApp.**
3. **SMS por um provedor externo (Twilio)**, chamado direto pelo job.
4. **SMS pelo Twilio atrás de uma interface de canal**, em que cada canal é uma implementação.

## Decisão

Opção escolhida: **4. SMS via Twilio atrás da interface `CanalLembrete`**, com um único canal para todas as clínicas, escolhido por configuração.

- **Opção 1:** recusada. Helena: "acho que não resolve. o paciente não abre o e-mail, não é questão de horário". Rafael: "ficar só no e-mail não resolve as faltas. vamos de SMS".
- **Opção 2:** adiada. Juliana: "whatsapp oficial hoje é bem burocrático".
- **Opção 3:** recusada em favor da 4. Rafael, em duas mensagens seguidas: "ok. então o job não chama o Twilio direto. cria uma interface `CanalLembrete` com `enviar($paciente, $mensagem)`, e o e-mail vira só uma implementação dela"; "o SMS é outra implementação. quando vier whatsapp é só mais uma".
- **Provedor:** "olhei o Twilio, API simples e tem número brasileiro" (Rafael).
- **Quem escolhe o canal:** Juliana perguntou se seria a clínica nas configurações. Rafael: "por enquanto simples: um canal pra todo mundo, configurado no .env".

No código: `850b301` cria a interface `app/Lembretes/CanalLembrete.php` e a implementação de e-mail, e o job passa a depender da interface. `8aad430` cria `app/Lembretes/Canais/SmsTwilio.php` e `config/lembretes.php`. `ecca671` torna `sms` o canal padrão (`LEMBRETES_CANAL`). `8e6ba6a` cria o `LogCanal` para desenvolvimento. O SMS entrou em produção primeiro nas três parceiras, em 2020-03-16. O plano era levar "o resto na semana que vem se não aparecer problema" (Marcos); nenhuma fonte confirma a data desse segundo passo.

## Consequências

### Positivas

- Trocar ou somar canais não exige mexer no job. Em 2023 o WhatsApp entrou como mais uma implementação. Juliana resumiu: "a interface de 2020 se pagou". Marcos: "quase não mexemos no job" (#geral, 2023-09-12).
- Em desenvolvimento os canais rodam com driver `log` e não chamam provedores reais (`8e6ba6a`).

### Negativas

- Custo por mensagem ("uns centavos", Marcos, 2020-03-11). Em 2023 o custo do SMS foi um dos motivos para priorizar o WhatsApp ([ADR-016](ADR-016-whatsapp-cloud-api-como-canal-principal-com-fallback-sms.md)).
- Dependência do formato do telefone cadastrado. Números sem DDD falhavam e exigiram normalização para E.164 (`13eb367`, `app/Lembretes/Telefone.php`).
- Um canal global para todas as clínicas, sem escolha por clínica. A configuração por clínica, levantada pela Juliana, não foi feita.
- Instabilidade do provedor afeta os jobs. Em 2024-03-11 o "Twilio estourando timeout direto" gerou jobs presos e repetidos (ver [ADR-007](ADR-007-fila-redis-com-worker-dedicado-para-lembretes.md)).

## Needs Input

- **Needs Input:** se outros provedores de SMS foram comparados com o Twilio. Só consta a frase do Rafael: "olhei o Twilio, API simples e tem número brasileiro".

## Evidências

- **Commits:** `850b301` (2020-03-10, interface de canal), `8aad430` (2020-03-12, canal de SMS Twilio), `ecca671` (2020-03-16, configuração dos lembretes no env), `8e6ba6a` (2020-07-08, canal log em dev), `13eb367` (2020-09-09, telefone sem DDD).
- **Arquivos:** `app/Lembretes/CanalLembrete.php`, `app/Lembretes/Canais/SmsTwilio.php`, `app/Lembretes/Canais/EmailCanal.php` (só no histórico), `app/Lembretes/Canais/LogCanal.php`, `app/Lembretes/Telefone.php`, `config/lembretes.php`, `app/Providers/AppServiceProvider.php`.
- **Rastros:** `contexto/slack/arquitetura.md` (2020-03-10 a 2020-03-16; 2024-03-12), `contexto/slack/geral.md` (2023-09-12).
