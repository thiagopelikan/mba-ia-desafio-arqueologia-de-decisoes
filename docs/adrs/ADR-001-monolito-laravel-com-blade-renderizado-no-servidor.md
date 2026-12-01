---
status: Accepted
date: 2019-04-01
decision-makers: Rafael Lima (CTO), Juliana Prado (desenvolvedora), Helena Duarte (CEO)
---

# ADR-001: Monólito Laravel com telas Blade renderizadas no servidor

## Metadados

- **Status:** Accepted
- **Data:** 2019-04-01 (commit `92b00f0`, "remove frontend do skeleton, vamos de blade puro"; a escolha é registrada como "Decidido" na ata do kickoff de 2019-04-02)
- **Decisores:** Rafael Lima (CTO), Juliana Prado, Helena Duarte
- **Relações:** nenhuma relação de saída

## Contexto e problema

Em abril de 2019 a Horalis precisava pôr no ar um MVP de agendamento para três clínicas parceiras (Clínica Movimento, Odonto Vila Mariana e Clínica Integrar) em **três meses**, com produção "no começo de julho". A ata do kickoff registra que o prazo era "inegociável porque a primeira mensalidade das parceiras começa a contar em julho". O escopo era agenda por profissional, cadastro de pacientes, marcação pela recepção, lembrete por e-mail e um relatório simples. App do paciente ficou explicitamente fora do MVP.

O time técnico era de duas pessoas (Rafael e Juliana). A pergunta era como construir o sistema: que stack usar e se o front-end seria um projeto separado.

## Fatores de decisão

- Prazo de três meses, sem folga (ata do kickoff, seção 1).
- O time "domina PHP e Laravel e já entregou projetos assim" (ata, seção 2).
- Não havia espaço "para aprender stack nova nem para manter dois projetos (API + front)" (ata, seção 2).
- As telas do MVP "são formulários e listagens, sem necessidade de interface muito dinâmica" (ata, seção 2).

## Opções consideradas

1. **Monólito em PHP com Laravel, telas renderizadas no servidor em Blade, sem front-end separado.**
2. **Back-end em Node com uma SPA em React.**

## Decisão

Opção escolhida: **1. Monólito Laravel com Blade**.

A ata registra o motivo da recusa da opção 2: "ninguém do time tem experiência real com essa combinação e o prazo do MVP não comporta a curva de aprendizado". Rafael ressalvou que "pode fazer sentido rever no futuro se houver app ou front mais rico, mas não agora".

No código, o projeto nasce como Laravel 5.8 (`c5c258b`). No mesmo dia, o skeleton de front-end do Laravel (Vue, Sass, `webpack.mix.js`, `package.json`) é apagado (`92b00f0`), e o painel passa a ser um layout Blade com um CSS simples (`5a498bb`). O `docs/ARQUITETURA.md` de 2019 descreve o resultado: "Não existe front-end separado nem build de JavaScript: cada tela é uma view Blade".

## Consequências

### Positivas

- O MVP entrou no ar no prazo. Rafael escreveu no #arquitetura em 2019-07-01: "MVP no ar pras três parceiras".
- Uma base de código e um único artefato de deploy. No HEAD, o painel continua em Blade (`resources/views/`) com o CSS de `public/css/painel.css`, sem build de JavaScript.
- As atualizações de framework foram feitas no mesmo repositório, sem reescrita: Laravel 6 (`5f57d55`), 8 (`2069974`), 9 (`9cae2ef`) e 10 (`40d1dc9`).

### Negativas

- A ressalva do Rafael se materializou em 2021. Quando o app do paciente chegou, a API foi colocada dentro do mesmo monólito ([ADR-009](ADR-009-api-rest-versionada-na-url-dentro-do-monolito.md)). Hoje a mesma imagem roda o painel, a API, o worker de filas e o scheduler: o `docker-compose.yml` usa `horalis-app:dev` para `app`, `worker` e `scheduler`.
- Nenhuma tela tem interatividade no cliente além do que o HTML e o CSS oferecem. As fontes não registram se isso virou problema.

## Divergências entre as fontes

- **Data da decisão.** A ata de 2019-04-02 apresenta a stack como "Decidido" na reunião. O histórico, porém, mostra o projeto Laravel criado (`c5c258b`) e o front-end removido "vamos de blade puro" (`92b00f0`) em **2019-04-01**, um dia antes. A própria ata ainda dá ao Rafael a tarefa de "criar repositório, projeto Laravel" até 05/04. **Fonte adotada para a data: o commit `92b00f0`**, porque prova que a decisão já estava em vigor em 2019-04-01. A ata é a fonte do porquê e das alternativas, e é coerente com o que o commit fez.

## Needs Input

- **Needs Input:** quem decidiu e quando, antes do kickoff, já que o commit é anterior à reunião. A decisão pode ter sido combinada entre Rafael e Helena e apenas formalizada na ata. Nenhuma fonte registra isso.
- **Needs Input:** o `docs/ARQUITETURA.md` de julho de 2019 lista em "Próximos passos" "Separar a agenda num microsserviço em 2020". Nenhuma fonte registra se essa ideia foi avaliada e abandonada. No HEAD, a lógica de agenda continua dentro do monólito: o commit `e3b2252` (2025) extraiu a disponibilidade para uma classe de serviço interna, `app/Agenda/Disponibilidade.php`.

## Evidências

- **Commits:** `c5c258b` (2019-04-01, projeto inicial Laravel 5.8), `92b00f0` (2019-04-01, remove o front-end do skeleton), `5a498bb` (2019-04-04, layout base do painel em Blade), `40d1dc9` (2023-07-11, Laravel 10 e PHP 8.2).
- **Arquivos:** `composer.json`, `resources/views/layouts/painel.blade.php`, `public/css/painel.css`, `routes/web.php`, `docker-compose.yml`, `docs/ARQUITETURA.md`.
- **Rastros:** `contexto/atas/2019-04-02-kickoff-tecnico.md` (seções 1 e 2), `docs/ARQUITETURA.md` (Visão geral e Próximos passos), `contexto/slack/arquitetura.md` (2019-07-01; 2021-02-17, "tudo blade. a api mora no mesmo monolito").
