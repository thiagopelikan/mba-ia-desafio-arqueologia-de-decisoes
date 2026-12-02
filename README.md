# Arqueologia de Decisões: Horalis

Entrega do desafio "Arqueologia de Decisões: Reconstruindo o Porquê de um Legado com IA", do módulo Design Docs com IA do MBA. O enunciado original está no [README do repositório base](https://github.com/devfullcycle/mba-ia-desafio-arqueologia-de-decisoes/blob/683762ff17c93179b597bb06c703a80d82d82d06/README.md).

O objetivo foi reconstruir, a partir do código, do histórico do git e de rastros incompletos, as decisões arquiteturais da Horalis (2019 a 2025) e o retrato da arquitetura de hoje, sem inventar nada. Este README conta como conduzi a IA nesse trabalho: o que pedi, o que cada agente fez, os erros que a IA cometeu e como eles foram corrigidos.

Neste README, a primeira pessoa é sempre a minha, do aluno. "O agente principal" é o Claude Code, que executou a maior parte do trabalho, e os subagentes aparecem pelo nome.

## Como navegar a entrega

| O quê | Onde | Para que serve |
|---|---|---|
| Índice das decisões | [`docs/adrs/README.md`](docs/adrs/README.md) | Linha do tempo, grafo Mermaid das relações, mapa de Needs Input e divergências, e candidatos descartados pela regra dos 3 Es |
| 16 ADRs (MADR) | [`docs/adrs/ADR-001-...md`](docs/adrs/) a `ADR-016-...md` | Uma decisão por arquivo, com status, data, relações, opções, consequências e evidências (commits, arquivos e rastros) |
| HLD do estado atual | [`docs/HLD.md`](docs/HLD.md) | Objetivo técnico, arquitetura, componentes, fluxos, modelo de dados, interfaces, escalabilidade, segurança, observabilidade e riscos |
| C4 níveis 1 a 3 | [`docs/c4/horalis-c1.puml`](docs/c4/horalis-c1.puml), [`horalis-c2.puml`](docs/c4/horalis-c2.puml), [`horalis-c3.puml`](docs/c4/horalis-c3.puml) | Contexto, containers (com a tecnologia de cada relação) e componentes da aplicação Laravel |
| Artefatos do processo | [`docs/adrs/_processo/`](docs/adrs/_processo/) | Saída bruta do agente de mapeamento (não é fonte) e os scripts de verificação |

**Ordem sugerida de leitura:**

1. Este README.
2. [`docs/HLD.md`](docs/HLD.md): como o sistema é hoje.
3. [`docs/adrs/README.md`](docs/adrs/README.md): a linha do tempo e o grafo.
4. As ADRs pelos grupos do grafo do índice:
   - base: 001 e 002;
   - isolamento e dados sensíveis: 003, 014 e 015;
   - hospedagem: 004 e 011;
   - estado fora das instâncias: 006, 012 e 013;
   - lembretes: 005, 007, 008 e 016;
   - API do app: 009 e 010.
5. Os diagramas C4 para visualizar.

Para ver os diagramas:

```
java -jar plantuml.jar -checkonly "docs/c4/*.puml"   # checagem de sintaxe do critério de aceite
java -jar plantuml.jar -tpng "docs/c4/*.puml"        # gera os PNGs ao lado dos .puml
```

## Ferramentas de IA e o papel de cada uma

| Ferramenta | Papel |
|---|---|
| **Claude Code** (modelo Claude Opus 5.5), agente principal | Leu o histórico pelo terminal (`git log --name-status`, `git show` nos commits-chave), os rastros e o código do HEAD. Planejou a investigação e delegou o mapeamento e o C4 aos subagentes. Conferiu as saídas deles contra as fontes, escreveu as ADRs, o índice, o HLD e este README, e escreveu e rodou os scripts de verificação. |
| **Plugin `adrs-management`**, agente `adr-analyzer` (plugins do professor, `fullcycle-claude-marketplace`) | Fez um mapeamento **independente** do sistema e a lista de candidatos a ADR (fases 1 e 2 do plugin), salvos em [`docs/adrs/_processo/`](docs/adrs/_processo/). Serviu de segunda opinião: onde ele e a leitura direta das fontes divergiam, a fonte decidia. |
| **Plugin `diagrams-generator`**, agente `c4-diagram-generator` | Gerou o rascunho dos três `.puml`. O gerador parte de um FDD, que este repositório não tem. No lugar, recebeu o **HLD** já conferido, com regras explícitas: só o estado atual, stdlib C4 e tecnologia em toda relação do C2. |

Ferramentas sem IA usadas para verificar o que a IA produziu:

- `git`: `cat-file -e` para hashes e `log main -- <caminho>` para caminhos;
- PlantUML: `-checkonly` e render em PNG para inspeção visual, com a versão local (1.2026.6) e com o `plantuml.jar` oficial das releases (1.2026.10), na mesma forma de execução do critério de aceite;
- mermaid-cli: renderiza cada bloco Mermaid para validar a sintaxe;
- um script Python ([`docs/adrs/_processo/validar_adrs.py`](docs/adrs/_processo/validar_adrs.py)) que reproduz as checagens mecânicas dos critérios de aceite;
- outro script ([`docs/adrs/_processo/conferir_citacoes.py`](docs/adrs/_processo/conferir_citacoes.py)) que procura literalmente nas fontes cada citação entre aspas.

## Como o trabalho foi organizado

O trabalho todo foi feito numa sessão do Claude Code. Passei o enunciado completo e pedi planejamento, atenção às situações que o enunciado não mapeia e verificação de tudo. O agente principal seguiu esta ordem:

1. **Fork público e clone completo**, sem `--depth`. O HEAD do fork é o último commit do base (`683762f`), e o histórico tem 163 commits.
2. **Rastros primeiro, começando pelo `contexto/LEIA-ME.md`.** Depois vieram as duas atas, o e-mail da DPO, os dois canais do Slack, o `docs/ARQUITETURA.md` (e seus dois commits) e o postmortem. Daí saiu uma linha do tempo dos porquês e dos avisos: material incompleto, "sempre foi assim", chat de memória.
3. **Histórico completo com arquivos tocados** (`git log --reverse --name-status`). Com ele, o agente montou o mapa de commits por tema e procurou corpo de mensagem nos commits; só os reverts têm. Em seguida, rodou `git show` nos commits de cada decisão candidata, para confirmar no diff o que mudou de fato: o `search_path` por schema, o job da fila, o `match` da fábrica de canais, a URL pré-assinada, os casts `encrypted` e o `tenant_id`.
4. **Código do HEAD:** `docker-compose.yml`, rotas, kernels, tenancy, lembretes, anexos, models, migrations e configs. Essa leitura é a base do HLD e dos riscos.
5. **Mapeamento independente em paralelo.** Enquanto o agente principal lia as fontes, o `adr-analyzer` fez o mapeamento por conta própria. A comparação das duas listas revelou os erros descritos mais abaixo.
6. **Seleção das decisões** pela regra dos 3 Es, pelo teto de 16 ADRs e pela regra de data: a data da ADR precisa coincidir com um commit ou rastro citado e cair entre o primeiro registro da decisão e o último commit que a implementa. Ficaram 16 ADRs e, depois da regressão, 22 candidatos descartados.
7. **ADRs, uma a uma, com citação literal das fontes.** Cada porquê traz quem disse e onde. O que nenhuma fonte responde virou Needs Input. Em seguida, o script de validação rodou sobre o conjunto.
8. **Índice:** a tabela da linha do tempo e o grafo Mermaid, com as setas derivadas dos metadados. O script confere par a par se cada relação dos metadados tem seta e se cada seta tem relação. O mermaid-cli confirmou a renderização.
9. **HLD conferido no código,** com links para as ADRs vigentes e uma seção "O que não existe mais", para que um agente não trate o `ARQUITETURA.md` de 2019 como atual.
10. **C4 a partir do HLD.** O `c4-diagram-generator` fez o rascunho, e o agente principal o conferiu no código, no `-checkonly` e na imagem renderizada.
11. **Verificação das restrições:** `merge-base --is-ancestor` e o `diff --stat` fora das pastas permitidas.
12. **Regressão antes do push**, que eu pedi depois de receber a primeira versão completa. Foram quatro frentes:
    - um script que procura nas fontes cada trecho entre aspas das ADRs e do HLD ([`conferir_citacoes.py`](docs/adrs/_processo/conferir_citacoes.py));
    - a reconferência, no diff, de cada fato atribuído a um commit;
    - a lista de todos os commits não citados na entrega, revisados um a um atrás de candidatos esquecidos;
    - os casos de borda das checagens automáticas: rotas entre crases que parecem caminho, caminhos dentro de citações e o YAML do front matter.
    
    O que a regressão encontrou está no erro 8.
13. **Minha revisão da entrega.** Pedi que o agente explicasse a divergência da ADR-005. Ele mostrou o risco de a decisão ser lida como não ADR, por causa do "por enquanto" do Rafael. Ao reler as fontes para responder, achou também uma divergência de autoria e data que a regressão não tinha pegado. Decidi manter a ADR-005 e registrar a divergência nela. Só depois disso autorizei o push. Em seguida, pedi a revisão do tom deste README. Antes de autorizar o push dessa revisão, pedi para ver os diagramas renderizados e validei os oito: C1, C2 e C3, o grafo de relações das ADRs e os quatro diagramas do HLD.

Resumindo a divisão do trabalho: eu defini o escopo e o nível de exigência, pedi a regressão, tomei a decisão de manter a ADR-005, validei os diagramas e só autorizei o push depois das verificações. A leitura das fontes, a escrita e as verificações ficaram com o agente principal, sempre com a regra de citar a fonte de cada afirmação.

## Prompts

**1. Prompt inicial da sessão** (meu, com o enunciado colado logo abaixo):

```text
Tenho um projeto do meu MBA para fazer, preciso que vc analise todas as seções com
muito planejamento e usando nosso harness quero que vc entenda tudo o que está sendo
pedido. Analise as questões, entenda situações não mapeadas, encontre soluções e
desenvolva o que for pedido.
```

**2. Prompt do agente principal para o subagente `adr-analyzer`.** É uma adaptação das fases 1 e 2 do plugin às regras do desafio: data com fonte, hash copiado do git log, Needs Input e divergência registrada.

```text
Você vai mapear um sistema legado para reconstruir as decisões arquiteturais dele
(fases 1 e 2 do seu processo: mapeamento + identificação de ADRs potenciais), mas com
regras específicas deste projeto.

Fontes que você DEVE usar:
1. O código no HEAD (app/, config/, routes/, database/migrations/, docker-compose.yml, docker/).
2. O histórico do git completo: rode `git log --reverse --format='%h %ad %an | %s'
   --date=short --name-status` e `git show <hash>` nos commits relevantes. O histórico é
   a única prova de QUANDO algo mudou.
3. Os rastros: contexto/LEIA-ME.md (leia primeiro), contexto/atas/*.md,
   contexto/emails/*.md, contexto/slack/*.md, docs/ARQUITETURA.md (escrito em 2019, está
   desatualizado) e docs/postmortems/*.md. Os rastros são a única fonte do PORQUÊ.

Regras obrigatórias:
- NÃO altere nenhum arquivo fora de docs/adrs/_processo/. Não crie arquivos
  ADR-NNN-*.md. Não faça commits.
- Para cada decisão candidata, registre: título; data da decisão (AAAA-MM-DD) e de onde a
  data saiu; hashes de commit que a implementam (curtos, copiados do git log, nunca
  inventados); arquivos do repositório envolvidos; o rastro de onde sai o motivo, com
  citação literal curta; alternativas consideradas, se alguma fonte as registra; status
  provável hoje e qual decisão a substitui ou emenda, se houver.
- Se nenhuma fonte disser o motivo ou as alternativas, escreva literalmente "Needs Input"
  e diga o que falta saber. Não preencha com o que "parece razoável".
- Se duas fontes discordarem sobre o motivo de uma decisão, registre as duas versões com
  a citação.
- No fim, liste os candidatos que você avaliou e que NÃO devem virar ADR pela regra dos
  3 Es (estrutural, evidente, estável), com o hash ou rastro e o E que falha.
```

**3. Prompt do agente principal para o subagente `c4-diagram-generator`.** O plugin pede um FDD, e o HLD entrou no lugar dele. Trecho:

```text
Gere os diagramas C4 da Horalis em PlantUML, níveis 1, 2 e 3. Este projeto não tem FDD.
A fonte de entrada é o HLD do estado atual: docs/HLD.md. Você pode e deve conferir no
código do repositório qualquer afirmação antes de desenhá-la.

1. Gere exatamente três arquivos: docs/c4/horalis-c1.puml, horalis-c2.puml e
   horalis-c3.puml. Não gere nível 4, imagens nem README.
2. Use a stdlib do PlantUML: !include <C4/C4_Context>, <C4/C4_Container>, <C4/C4_Component>.
3. Retrate SÓ o sistema de hoje. Não desenhe nada que deixou de existir: schema por
   clínica, VPS, cron do servidor, e-mail/SMTP/Mailhog, disco local de anexos, GraphQL,
   Meilisearch.
5. C2: todos os containers que existem hoje [...]. TODA relação (Rel) precisa trazer a
   tecnologia ou o protocolo no terceiro parâmetro.
8. Ao final, rode `plantuml -checkonly docs/c4/*.puml` e corrija até o código de saída ser 0.
```

**4. Pedido de regressão antes do push** (meu, depois de receber a primeira versão completa):

```text
antes do push, faça uma regressão para encontrar eventuais esquecimentos, casos não
mapeados, exceções que deixamos passar
```

**5. Questionamento da ADR-005** (meu, em duas mensagens: a pergunta e, depois da explicação do agente, a decisão):

```text
me explique o ponto de divergencia da ADR 005

Adicione a seção de divergência de fontes e continue considerando a ADR
```

**6. A pergunta de controle** que o agente principal aplicou a cada afirmação, nas saídas dos subagentes e no próprio texto:

```text
De onde saiu isso? Cite o commit (hash), o arquivo ou a linha do rastro.
Se a resposta for "é o mais provável", não entra como fato: vira Needs Input.
```

## Erros da IA encontrados e corrigidos

Os erros abaixo aconteceram nesta entrega. Para cada um vão a evidência que o denunciou e a correção. Os quatro primeiros são do `adr-analyzer` e estão na saída bruta dele, preservada em [`docs/adrs/_processo/candidatos-ia.md`](docs/adrs/_processo/candidatos-ia.md).

1. **Data deduzida pelo calendário, sem fonte (candidato C10, migração para a AWS).**
   - **Erro:** o agente datou a decisão em "2021-06-04 (sexta-feira anterior à mensagem de 2021-06-07 'a migração da VPS pra AWS terminou na sexta')".
   - **Evidência:** `git log --since='2021-06-04 00:00' --until='2021-06-04 23:59'` volta vazio, e nenhum rastro contém "2021-06-04". O desafio exige que a data coincida com um commit ou rastro citado. Além disso, essa seria a data da conclusão, não da decisão.
   - **Correção:** [ADR-011](docs/adrs/ADR-011-migracao-da-producao-para-a-aws.md) usa 2021-06-07, a mensagem citada. A data real da decisão ficou como Needs Input.

2. **Experimento registrado como ADR `Rejected` (candidato C15, Scout + Meilisearch).**
   - **Erro:** o agente propôs uma ADR com status Rejected.
   - **Evidência:** #geral de 2023-05-09, Rafael: "ok, mas é teste. duas semanas e a gente decide". Três reverts em 2023-06-06 (`a9de541`, `307e564`, `c99efbb`) e nada restou na arquitetura. Falha em **estável**. O critério do desafio diz que nenhuma ADR, "em nenhum status", pode registrar um caso que não é matéria de ADR.
   - **Correção:** entrou na lista de descartes do [índice](docs/adrs/README.md#candidatos-avaliados-que-não-viraram-adr), com a justificativa.

3. **Remoção de código morto tratada como decisão com Needs Input (candidato C17, canal de e-mail).**
   - **Erro:** o agente pediu "Needs Input" sobre o motivo de `5b4aca3` e o tratou como decisão.
   - **Evidência:** no commit `16d93d2`, a `FabricaDeCanais` só tem `match` para `'whatsapp'` e `'sms'`, e `config/lembretes.php` lista `['whatsapp', 'sms']`. O `EmailCanal` ficou inalcançável desde então, e a remoção de dezembro só apagou código que não rodava.
   - **Correção:** descartado (falha em **estrutural**). O fato aparece como consequência em [ADR-016](docs/adrs/ADR-016-whatsapp-cloud-api-como-canal-principal-com-fallback-sms.md).

4. **Needs Input onde a fonte responde (candidato C09, commit `9356b12`).**
   - **Erro:** o agente disse que o motivo da troca do header `X-Clinica` pelo dono do token "não está em rastro nenhum".
   - **Evidência:** a ata de 2022-05-20 planejou "um middleware identifica a clínica do usuário logado (ou do token, na API)". O `9356b12` ("fix(api)") alinhou o código ao plano.
   - **Correção:** registrado como divergência entre plano e primeira implementação em [ADR-015](docs/adrs/ADR-015-schema-unico-com-tenant-id-e-escopo-global.md).

5. **Caminhos citados só pelo nome do arquivo.**
   - **Erro:** a saída do `adr-analyzer` cita `2022_06_28_113000_remove_schema_from_tenants_table.php` sem a pasta.
   - **Evidência:** `git log main --oneline -- 2022_06_28_113000_remove_schema_from_tenants_table.php` volta vazio. Pelo critério de evidência do desafio, isso conta como caminho inexistente.
   - **Correção:** as ADRs usam sempre o caminho completo, e o script de validação reprova qualquer caminho que não exista no HEAD nem no histórico da `main`.

6. **Diagrama que compila mas renderiza errado (rascunho do C2).**
   - **Erro:** o `c4-diagram-generator` escreveu `System_Ext(whatsapp, "WhatsApp Cloud API (Meta)", "Graph API", "Envio do lembrete por template")`. O 4º parâmetro de `System_Ext` é o **sprite**, não a descrição.
   - **Evidência:** o `-checkonly` passou, mas o PNG renderizado mostrava os textos `<$Envio do lembrete por template>` e `<$Recebe exceções e traces>` nas caixas da Meta, da Twilio e do Sentry.
   - **Correção:** a descrição foi para o 3º parâmetro, e o mesmo padrão foi corrigido no C3. Por isso o C4 também foi conferido pela imagem: o `-checkonly` valida a sintaxe, não o resultado visual.

7. **Afirmações sem fonte do agente principal, encontradas na revisão.**
   - **Erro:** nos primeiros rascunhos, a [ADR-011](docs/adrs/ADR-011-migracao-da-producao-para-a-aws.md) dizia que os backups passaram a ser "a cargo da AWS". A [ADR-013](docs/adrs/ADR-013-sessao-e-cache-no-redis.md) dizia que o login foi testado ao alternar entre instâncias. A [ADR-008](docs/adrs/ADR-008-sms-via-twilio-atras-da-interface-canal-lembrete.md) dava como fato que o SMS chegou às demais clínicas "na semana seguinte".
   - **Evidência:** nenhuma fonte fala de backup na AWS. O Slack de 2021-08-18 diz "testei upload e download alternando instância", sem mencionar login. A frase da semana seguinte era um plano condicional ("o resto na semana que vem se não aparecer problema").
   - **Correção:** as três frases foram reescritas para dizer só o que a fonte diz.

8. **Erros do agente principal que só a regressão encontrou.**
   - **Citações costuradas ou alteradas.** O `conferir_citacoes.py` não achou nas fontes cinco trechos entre aspas:
     - em [ADR-011](docs/adrs/ADR-011-migracao-da-producao-para-a-aws.md), apareceu "porque a gente nem tá na aws", mas o Slack diz "sqs seria legal mas a gente nem tá na aws";
     - em [ADR-008](docs/adrs/ADR-008-sms-via-twilio-atras-da-interface-canal-lembrete.md), apareceu "olhou o Twilio", mas o original é "olhei o Twilio";
     - no R14 do HLD, apareceu "para a próxima versão", mas o original é "no app entra na próxima versão";
     - em [ADR-007](docs/adrs/ADR-007-fila-redis-com-worker-dedicado-para-lembretes.md) e na ADR-008, mensagens diferentes do Slack tinham sido juntadas numa citação só.
     
     Todos os trechos foram reescritos para ficarem idênticos à fonte, ou separados em citações distintas.
   - **Fatos atribuídos ao commit errado.** A reconferência dos diffs mostrou quatro casos:
     - o `retry_after` de 90 s não mudou em `83763e2`, porque "já tá em 90" (Thiago);
     - o `72295a3` não cria o disco `s3`, só adiciona o driver, as variáveis e o S3 local;
     - a checagem de CPF duplicado pelo hash entrou em `827b1b7`, não em `98ff77d`;
     - o "Próximos passos" do `ARQUITETURA.md` entrou em `fd9a487`, não em `dd800dc`.
   - **Fato que faltava.** O `4115d91` filtrava só `status = agendado`, então agendamentos confirmados ficaram sem lembrete até `c068e49` (2025). A [ADR-005](docs/adrs/ADR-005-lembretes-sincronos-por-comando-agendado-no-cron.md) dizia apenas que o commit ignorava cancelados.
   - **Candidatos esquecidos.** A lista de commits não citados levou a sete linhas novas na tabela de descartes, entre elas a push notification do app (citada no Slack, sem nenhum commit) e o fuso padrão. Levou também à senha do app cadastrada pela recepção (`7e10085`), que entrou na ADR-010 e no risco R18 do HLD.
   - **Rotas entre crases.** Tokens como `/api/v1` entre crases nas ADRs poderiam ser lidos como caminho por uma checagem automática (`git log -- /api/v1` falha). Ficaram sem crase. A chave do S3 virou prosa, e duas citações do Slack que continham caminhos inexistentes foram reescritas.
   - **Divergência que escapou da regressão.** Quando perguntei sobre a ADR-005, o agente releu as fontes e encontrou uma divergência de autoria e data: a Juliana anuncia o lembrete pronto em 2019-06-03, e o commit `2187466` é do Rafael, em 2019-06-04. Ela ficou registrada na [ADR-005](docs/adrs/ADR-005-lembretes-sincronos-por-comando-agendado-no-cron.md), com a fonte adotada para a data.

## Decisões de julgamento em situações que o enunciado não mapeia

- **Teto de 16 ADRs.** O mapeamento independente chegou a 17 candidatos. A interface `CanalLembrete` e o SMS via Twilio viraram uma ADR só, porque são a mesma conversa e a mesma decisão do Rafael em 2020-03-10. As decisões de 2019 que foram desfeitas (lembrete síncrono, disco local e VPS) continuam como ADRs próprias. Sem elas, as relações `supersedes` que as fontes sustentam não teriam como ser registradas.
- **ADR-005 apesar do "por enquanto".** O Rafael aprovou o envio síncrono com "por enquanto síncrono mesmo, são 3 clínicas", e o mecanismo durou cerca de oito meses. O `adr-analyzer` o descartou por falhar em "Estável". Depois de discutir esse risco com o agente, decidi manter a ADR, porque era o mecanismo de produção, não um experimento:
  - é estrutural: o `docs/ARQUITETURA.md` desenha o fluxo cron → `schedule:run` → `lembretes:enviar` → SMTP;
  - é evidente: está na ata, no Slack e em `2187466`;
  - é estável: só saiu quando falhou por volume.
  
  Além disso, a [ADR-007](docs/adrs/ADR-007-fila-redis-com-worker-dedicado-para-lembretes.md) diz que tira o envio de dentro do comando, e essa substituição precisa de uma ADR do outro lado.
- **Data quando o commit vem antes da ata.** O projeto Laravel e o "vamos de blade puro" (`92b00f0`) são de 2019-04-01, um dia antes da ata do kickoff. A [ADR-001](docs/adrs/ADR-001-monolito-laravel-com-blade-renderizado-no-servidor.md) usa a data do commit, que prova a decisão em vigor, e registra a divergência.
- **Divergência central sobre o motivo da unificação do banco.** A ata diz que o motivo foi o deploy. O #geral de 2023 diz que foi a economia de RDS. A [ADR-015](docs/adrs/ADR-015-schema-unico-com-tenant-id-e-escopo-global.md) adota a ata e explica a escolha.
- **Produção e desenvolvimento.** O repositório só mostra o compose de desenvolvimento. O HLD separa o que está no código do que só os rastros contam sobre a AWS. O C2 mostra os containers do repositório, com o serviço de produção correspondente (RDS, ElastiCache, S3) na descrição.
- **Riscos fora das ADRs.** Problemas encontrados no código ficaram na seção de riscos do [HLD](docs/HLD.md#10-riscos), não nas ADRs. Exemplos: o `TenantScope` não filtra sem contexto, papéis não são verificados, tokens não expiram, feriados móveis param em 2020.

## Verificação final

- `python3 -I docs/adrs/_processo/conferir_citacoes.py . docs/adrs/ADR-*.md docs/HLD.md`: as citações das ADRs e do HLD batem com as fontes. Os únicos trechos que o script ainda aponta são falsos positivos: rótulos de diagramas Mermaid, aspas internas trocadas por simples e um texto da ADR-001 lido entre duas citações.
- `python3 -I docs/adrs/_processo/validar_adrs.py .` confere 16 ADRs: nomes, numeração contínua, datas em ordem, status, seções, hashes, caminhos, relações bidirecionais e coerência com o Mermaid. Resultado: nenhum erro.
- `java -jar plantuml.jar -checkonly "docs/c4/*.puml"` retorna 0 com o jar oficial 1.2026.10. Os PNGs foram gerados à parte e inspecionados.
- Depois do push, o grafo do índice e os quatro diagramas Mermaid do HLD foram abertos no GitHub e renderizaram sem erro.
- Validei pessoalmente os oito diagramas renderizados a partir dos arquivos commitados: os C4 pelo jar oficial e os Mermaid pelo mermaid-cli.
- `git merge-base --is-ancestor 683762f main` retorna 0.
- `git diff --stat 683762f main -- . ':!docs/adrs' ':!docs/HLD.md' ':!docs/c4' ':!README.md'` não lista nenhum arquivo.
