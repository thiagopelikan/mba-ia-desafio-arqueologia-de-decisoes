---
status: Accepted
date: 2021-06-07
decision-makers: Needs Input (o registro é do Rafael Lima, CTO)
---

# ADR-011: Migração da produção da VPS para a AWS (RDS, ElastiCache e contêineres da aplicação)

## Metadados

- **Status:** Accepted
- **Data:** 2021-06-07 (#arquitetura, Rafael: "pra registrar aqui: a migração da VPS pra AWS terminou na sexta"). É a data do primeiro registro textual. A data em que a decisão foi tomada é **Needs Input** (ver abaixo).
- **Decisores:** **Needs Input.** Nenhuma fonte diz quem decidiu.
- **Relações:**
  - supersedes [ADR-004: Hospedagem de produção em uma VPS única](ADR-004-hospedagem-em-uma-vps-unica.md)

## Contexto e problema

De 2019 a meados de 2021 a produção rodava numa VPS única ([ADR-004](ADR-004-hospedagem-em-uma-vps-unica.md)), com sinais de aperto registrados no #arquitetura: SMTP lento e Postgres "apertado [...] de tarde" (2020-02-11 e 2020-02-12) e disco em 85% (2020-05-06).

O único registro da mudança é uma mensagem de fechamento. Rafael, em 2021-06-07: "pra registrar aqui: a migração da VPS pra AWS terminou na sexta. RDS, ElastiCache, aplicação e worker rodando lá. a VPS desliga dia 30".

**Needs Input: o problema que a migração resolvia.** Os sinais de aperto acima são anteriores à mudança, mas nenhuma fonte os liga à decisão de sair da VPS.

## Fatores de decisão

- **Needs Input.** Nenhuma fonte registra os critérios: custo, disponibilidade, capacidade, serviços gerenciados ou outro.

## Opções consideradas

1. **AWS com serviços gerenciados** (RDS para o PostgreSQL, ElastiCache para o Redis) **e a aplicação e o worker em contêineres**, que é o que foi feito.
2. **Needs Input:** nenhuma alternativa registrada, como VPS maior ou outro provedor.

## Decisão

Opção escolhida: **produção na AWS.** O que as fontes permitem afirmar sobre o resultado:

- Banco no **Amazon RDS** (PostgreSQL) e Redis no **ElastiCache**: #arquitetura, 2021-06-07, e postmortem de 2022 ("Postgres gerenciado na AWS (RDS), uma instância"; "Redis gerenciado (ElastiCache) para fila e sessões").
- Aplicação preparada para rodar atrás de balanceador: `TrustProxies` aceitando todos os proxies e log em `stderr` (`69b2887`, 2021-05-11, um mês antes do anúncio). A partir de 2021-08-09 rodaram duas instâncias atrás do balanceador (#arquitetura; postmortem).
- Saída da VPS: o script de deploy por SSH, o crontab e a configuração do supervisor foram removidos (`cad4e26`, 2021-06-08). O scheduler ganhou contêiner próprio rodando `schedule:work`, no lugar do crontab da VPS (`d93c79b`, 2021-06-15). Uma rota de health check veio logo depois (`3f8c39d`).
- O deploy passou a ser feito "pela pipeline", que "atualiza o código nas duas instâncias", roda as migrations e reinicia o worker (postmortem).
- O disco do banco tem criptografia em repouso. Segundo o e-mail da DPO de 2022-05-03: "o banco na AWS já está com criptografia de disco ativada".

**Needs Input: o porquê.** Ver a seção Needs Input.

## Consequências

### Positivas

- A aplicação pôde ter mais de uma instância atrás do balanceador. Ao fazer isso em 2021-08-09, o time descobriu o estado local que impedia a escala horizontal (anexos e sessão), resolvido por [ADR-012](ADR-012-anexos-no-s3-com-url-pre-assinada.md) e [ADR-013](ADR-013-sessao-e-cache-no-redis.md).
- Banco e Redis passam a ser serviços gerenciados (RDS e ElastiCache) em vez de processos na mesma máquina da aplicação. Na VPS, o Rafael limpava dumps à mão (#arquitetura, 2020-05-06). As fontes não detalham como ficaram os backups na AWS.
- Criptografia de disco do banco já ativa (e-mail da DPO).

### Negativas

- Limites do serviço gerenciado passaram a pesar nas decisões: em 2022, "o limite de conexões do RDS já é uma preocupação hoje" (ata de 2022-05-20, opção b).
- Manutenções do provedor com indisponibilidade, por exemplo "atualização do RDS agendada pra quinta 22h, uns 10 min de indisponibilidade" (#arquitetura, 2024-02-07).
- A infraestrutura de produção e a pipeline de deploy não estão no repositório. O que existe sobre elas está só no Slack, no postmortem e no e-mail da DPO.

## Needs Input

- **Needs Input:** por que sair da VPS e por que a AWS. Custo, disponibilidade, crescimento, LGPD: nenhuma fonte responde.
- **Needs Input:** quais alternativas foram avaliadas.
- **Needs Input:** quando e por quem a decisão foi tomada. O primeiro indício no histórico é `69b2887` (2021-05-11), e o anúncio é de 2021-06-07.
- **Needs Input:** em que serviço de computação rodam a aplicação, o worker e o scheduler, e como a pipeline de deploy está definida. Nada disso está versionado.
- **Needs Input:** em 2020 o SQS foi recusado porque, nas palavras da Juliana, "a gente nem tá na aws", com a promessa do Rafael "se um dia a gente for pra lá a gente revê" ([ADR-007](ADR-007-fila-redis-com-worker-dedicado-para-lembretes.md)). Não há registro dessa revisão.

## Evidências

- **Commits:** `69b2887` (2021-05-11, configuração para rodar atrás do load balancer), `cad4e26` (2021-06-08, remove o script de deploy da VPS), `d93c79b` (2021-06-15, scheduler em contêiner próprio), `3f8c39d` (2021-06-22, rota de health check).
- **Arquivos:** `app/Http/Middleware/TrustProxies.php`, `.env.example`, `docker-compose.yml`, `routes/web.php`, `scripts/deploy.sh` (só no histórico).
- **Rastros:** `contexto/slack/arquitetura.md` (2021-06-07, 2021-08-10, 2024-02-07), `docs/postmortems/2022-04-12-deploy-travado.md` (Contexto da infraestrutura), `contexto/emails/2022-05-03-dpo-criptografia.md` (item 2), `contexto/atas/2022-05-20-reuniao-tenancy.md` (opção b).
