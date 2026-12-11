# Atendimento e segurança da org no Salesforce · NovaTech

[![CI](https://github.com/amaral-code/crm-service-cloud-security/actions/workflows/ci.yml/badge.svg)](https://github.com/amaral-code/crm-service-cloud-security/actions/workflows/ci.yml) [![Release](https://github.com/amaral-code/crm-service-cloud-security/actions/workflows/release.yml/badge.svg)](https://github.com/amaral-code/crm-service-cloud-security/actions/workflows/release.yml) [![Versão](https://img.shields.io/github/v/release/amaral-code/crm-service-cloud-security)](https://github.com/amaral-code/crm-service-cloud-security/releases)

[English](README.en.md)

**O atendimento e a segurança da org da NovaTech no Salesforce, em código e conferidos na própria org.** Filas, SLA, escalonamento e pesquisa de satisfação para o suporte; OWD privado, papéis, perfis mínimos e conjuntos de permissões para Vendas, Suporte e Diretoria. Uma matriz de perguntas e uma varredura dizem, consultando a org, quem lê, edita e apaga o quê.

## Como explicar em 1 minuto

1. **Problema:** no suporte, o caso urgente demorava mais que o de prioridade baixa (só 30,2% dentro do SLA de 8 h). E na org todo mundo via tudo: vendedor abria a oportunidade do colega, suporte via quanto o cliente paga.
2. **Decisão:** OWD privado e abrir só pelo papel ou por regra com nome; perfil mínimo (19 ou 20 permissões, contra 50 do padrão) e campos por conjunto de permissões; fila prioritária **antes** do tipo; tudo sem Omni-Channel nem Entitlements, que são licença para um time de 6.
3. **Engenharia:** metadado versionado, 60+ testes sem org, e duas perguntas à org que só leem: a **matriz** (34 perguntas com o esperado; sai com 1 se alguma não bater) e a **varredura** (tudo o que 5 pessoas podem nos 8 objetos, para o diff mostrar o que ninguém perguntou).
4. **Prova:** **34 de 34** perguntas de acesso batem na org; o escalonamento foi visto acontecer sozinho, 33 minutos depois de o caso abrir.
5. **O que deu errado:** permissão no Salesforce **só soma**. O perfil dizia "vendedor só lê a assinatura", mas um conjunto do projeto 02 somava editar e apagar: **o vendedor mexia no MRR pelo qual é medido**, nas datas que disparam o alerta de oportunidade parada e nas entradas do score. E o atendente podia voltar a data de abertura do caso e transformar um SLA estourado em cumprido.

## Onde ele entra

```mermaid
flowchart LR
    CRM["02 CRM de vendas<br/>org, modo migração"] --> S["04 atendimento e segurança"]
    MIG["03 migração<br/>contas e vendedores"] --> S
    G["01 gerador<br/>2.133 chamados"] --> S
    S --> L["14 lead scoring<br/>quem lê o score"]
    S --> U["21 componente LWC"]
    S --> Q["30 CPQ<br/>diretor aprova desconto"]
    L -. "conjuntos novos entram<br/>na varredura" .-> S
    Q -.-> S
```

## O que rodou e onde

| Peça | Ferramenta | Onde roda | Por quê |
| --- | --- | --- | --- |
| Visibilidade | OWD privado em Conta, Oportunidade, Lead e Caso; 10 papéis; 2 regras de compartilhamento | org Developer Edition | cada acesso tem um motivo com nome |
| Permissões | 3 perfis mínimos e 3 conjuntos de permissões | org | perfil para a função, conjunto para os campos |
| Atendimento | 4 filas por papel, regra de atribuição, regra de escalonamento, SLA em fórmula | org | prioridade antes do tipo |
| Pesquisa | 3 Flows (tela, pedido ao resolver, nota baixa) | org | ligar de volta para quem deu 1 ou 2 |
| Relatórios | 4 relatórios e 1 painel, pasta só da linha do atendimento e do CEO | org | SLA e satisfação |
| Usuários e carga | Python + Salesforce CLI (Bulk API 2.0) | local | 24 usuários e 2.133 casos, em modo migração |
| Prova de acesso | `UserRecordAccess`, `ObjectPermissions`, `FieldPermissions` | org, só leitura | o acesso somado de verdade, nos registros reais |
| CI | GitHub Actions: ruff, testes, conversão do manifesto | Linux | confere os metadados sem org |
| CD | deploy de teste (`--dry-run`) a cada push | GitHub Actions | **não roda**: falta o segredo `SF_AUTH_URL` |

## Problema

- **A prioridade não muda nada no atendimento.** Nos 2.133 chamados, o urgente demora mais que o de prioridade baixa (mediana de 11,7 h contra 8,9 h). Só **30,2% dos urgentes** são resolvidos em 8 horas.
- A satisfação média é 3,49, e **193 notas são 1 ou 2**, sem ninguém ligando de volta.
- **Todo mundo vê tudo.** Com o padrão público da org, o vendedor abre a oportunidade do colega e o suporte vê quanto cada cliente paga.

## Solução

### Atendimento

| Peça | O que faz |
| --- | --- |
| **SLA por prioridade** | Urgente 8 h, Alta 16 h, Média 24 h, Baixa 48 h; prazo, horas até resolver e situação (cumprido, estourado, no prazo) em fórmula |
| **4 filas e a regra de atribuição** | urgente vai para **Suporte prioritário** antes de qualquer tipo; depois financeiro (cobrança), técnico (integração, erro, desempenho) e geral. Membros por papel |
| **Escalonamento** | caso aberto que passa do prazo da sua prioridade vai para a fila prioritária |
| **Pesquisa de satisfação (3 Flows)** | botão **Registrar satisfação** no caso (tela com nota de 1 a 5); tarefa de aplicar a pesquisa quando o caso é resolvido sem nota; tarefa de prioridade alta para o supervisor quando a nota é 1 ou 2 |
| **Relatórios e painel** | SLA por prioridade, satisfação por categoria, casos por atendente, fila aberta; pasta visível só para a linha do atendimento e o CEO |

### Segurança

| Peça | O que faz |
| --- | --- |
| **OWD privado** | Conta, Oportunidade, Lead e Caso |
| **10 papéis** | CEO; diretoria comercial, gerente e vendedores de 4 regiões; diretoria de atendimento, supervisor e atendentes |
| **3 perfis** | o mínimo de cada função: **19 ou 20 permissões, contra 50 do Usuário Padrão** (sem API, sem Setup). Suporte não abre lead nem oportunidade; diretoria lê tudo e não edita nada; ninguém apaga |
| **3 conjuntos de permissões** | suporte edita o caso e lê a conta **sem o MRR**; vendas lê o caso; diretoria lê todos os campos |
| **2 regras de compartilhamento** | contas para o suporte, em leitura e sem as oportunidades; casos entre atendentes, um cobrindo o outro. O vendedor lê os casos **das contas dele** pelo papel, e não por regra: uma regra abriria todo caso para todo vendedor |
| **24 usuários** | os 15 vendedores do projeto 03 no perfil e no papel da região, mais CEO, 2 diretores, supervisor e 5 atendentes (fictícios, e-mail `.example`) |

A especificação completa, com cada nome de API, está em [`docs/especificacao.md`](docs/especificacao.md).

## Resultado

**Segurança provada pela própria org**, não por print. `UserRecordAccess` responde, para um usuário e um registro, se ele lê e se edita; objetos e campos saem das permissões **somadas** de todos os conjuntos do usuário.

- [`docs/matriz-de-acesso.md`](docs/matriz-de-acesso.md): 34 perguntas com o esperado da especificação. Em 02/12, 22 de 22. Em 10/12, com as perguntas novas, **23 de 34**; depois de corrigir e implantar, **34 de 34**.
- [`docs/varredura-de-acesso.md`](docs/varredura-de-acesso.md): tudo o que atendente, supervisor, vendedor, diretor e CEO podem nos 8 objetos, sem esperado. É ela que mostrou o que nenhuma pergunta cobria.

| Pergunta | Na org |
| --- | --- |
| Vendedor vê a oportunidade do colega do **mesmo papel**? | não |
| Vendedor lê o caso da conta dele? E o da conta de outro? | sim; não |
| Atendente lê a conta do cliente? E a oportunidade? E o MRR? | sim; não; não |
| Atendente edita o caso do colega? Supervisor, o do atendente? | sim; sim |
| Diretoria lê qualquer oportunidade? Edita? | sim; não |
| Vendedor muda o MRR da assinatura? Apaga a assinatura? | não; não (era sim; sim até 10/12) |
| Atendente volta a data de abertura do caso? | não (era sim até 10/12) |

**Atendimento**, com os 2.133 chamados carregados (0 falhas, sem criar nenhuma tarefa de pesquisa):

| Prioridade | SLA | Cumprido | Mediana |
| --- | ---: | ---: | ---: |
| Urgente | 8 h | **30,2%** | 11,7 h |
| Alta | 16 h | 67,2% | 10,3 h |
| Média | 24 h | 86,2% | 9,3 h |
| Baixa | 48 h | 97,0% | 8,9 h |

Esse é o ponto de partida que a fila prioritária e o escalonamento atacam. Satisfação: 1.292 notas, média **3,49** (de 3,46 em cobrança e erro a 3,53 em desempenho).

Testado na org: urgente de cobrança foi para a fila prioritária (a prioridade venceu o tipo); alta, média e baixa foram para financeiro, técnico e geral; resolvido sem nota criou a tarefa da pesquisa uma vez só; nota 2 criou a tarefa de alta prioridade para o supervisor. O **escalonamento** foi provado com uma entrada temporária de 30 minutos (o mínimo do Salesforce), só para um caso de assunto "Teste de escalonamento": o caso saiu de Suporte geral e foi para Suporte prioritário sozinho, **33 minutos depois de aberto**, marcado como escalado. A entrada de teste saiu da regra logo depois, e os casos de teste foram apagados.

## Falhas e achados

| Achado | Como apareceu | O que foi feito |
| --- | --- | --- |
| **O vendedor editava e apagava a assinatura, e com ela o MRR da conta** | matriz de 10/12/2026 | o perfil dizia "ler", mas o conjunto `NovaTech_Vendas` (projeto 02) somava criar, editar e apagar. Passou a só ler, com teste, e implantado |
| **O vendedor editava a chave da migração, a data de entrada na etapa, a marca do alerta de parada e as entradas do score** | varredura de 10/12/2026 | mudar a chave faz a próxima carga do projeto 03 duplicar; voltar a data cala o alerta; visitas e demonstração inflam o próprio lead. Os 10 campos passaram a só leitura para o vendedor; os Flows que os mantêm rodam no contexto do sistema e continuam gravando |
| **O atendente editava a data de abertura do caso** | a mesma varredura | a abertura é a base do SLA: voltá-la transformava estourado em cumprido. Abertura, fechamento e chave da migração passaram a só leitura para o suporte |
| **A diretoria não lia faixa e motivos do score** | matriz | a diretoria recebe o conjunto de leitura do projeto 14 quando ele existe na org; o campo e a leitura continuam sendo de lá |
| Pela REST, a regra de atribuição roda também na atualização | o caso voltava à fila a cada edição | integração manda `Sforce-Auto-Assign: false` |
| O retrieve trazia as regras de exemplo da org, com o e-mail do administrador | diff do retrieve | o manifesto lista as regras pelo nome; teste barra o contêiner |
| O relatório arredondava a nota média para a escala do campo | 3,46 virava 3 | fórmula de resumo com 2 casas |
| O Salesforce liga 2 permissões em todo perfil | retrieve do perfil | o teste lista a permissão exata de cada perfil |
| O deploy contínuo nunca rodou | o segredo `SF_AUTH_URL` não existe; o job pula e aparece como sucesso | documentado; criar o segredo é do dono da org |

A origem do caso ficou **sem valor padrão**: o gerador não registra o canal, e um padrão marcaria os 2.133 casos migrados como e-mail. As alternativas e o custo de cada decisão estão em [`docs/decisoes.md`](docs/decisoes.md); o que fazer quando algo quebra, no [runbook](docs/runbook.md).

## Limites

- **Uma org Developer Edition, sem sandbox**, compartilhada com os outros projetos: um deploy de outro repositório pode abrir acesso. A matriz e a varredura existem para pegar isso, mas só quando alguém as roda; o CI não tem acesso à org.
- **A varredura olha 5 pessoas e 8 objetos.** Outra pessoa com um conjunto próprio, ou um objeto novo, fica de fora até entrar na lista.
- **O SLA conta horas corridas**, sem horário comercial nem feriado; Entitlements e Milestones resolveriam, com licença.
- **O diretor comercial cria e edita cotação** (conjunto `NovaTech_Cotacao`, do projeto 30, onde ele aprova desconto); o CEO não vê cotação. A regra "diretoria lê tudo e não edita nada" tem essa exceção.
- **Os Flows gravam campos que o vendedor não edita** porque rodam no contexto do sistema. Um Flow novo configurado para rodar no contexto do usuário falharia nesses campos.
- O deploy pelo GitHub Actions não roda até o segredo `SF_AUTH_URL` ser criado.

## Como usar

```bash
sf org login web --alias novatech
sf project deploy start --source-dir force-app --target-org novatech --test-level NoTestRun

python -m venv .venv
source .venv/Scripts/activate              # Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt
pytest -q                                  # sem org
python -m atendimento usuarios --org novatech
python -m atendimento casos --org novatech
python -m atendimento acesso --org novatech   # docs/matriz-de-acesso.md; sai com 1 se não bater
python -m atendimento varredura --org novatech   # docs/varredura-de-acesso.md
```

O OWD precisa terminar o recálculo antes dos papéis: na primeira vez, aplique `objects/` sozinho e espere as 4 entidades aparecerem como privadas. A org precisa do CRM do projeto 02 (o modo migração e os campos de conta) e dos dados do projeto 03.

## CI/CD

| Workflow | Quando | O que faz |
| --- | --- | --- |
| CI (`ci.yml`) | push e pull request | lint com ruff; testes dos metadados e conversão do manifesto para o formato de deploy |
| Release (`release.yml`) | tag `v*` | roda os testes de novo, gera o pacote de metadados pronto para implantar e publica a release sozinho |
| Deploy (`deploy.yml`) | push na main que mexe em metadado; manual | deploy de teste na org (`--dry-run`, não grava); o manual com `implantar` grava |
| Dependabot | todo mês | pull request para atualizar actions e dependências; o CI decide se entra |

Nova versão: `git tag vX.Y.Z && git push origin vX.Y.Z`.

O deploy entra na org pelo segredo `SF_AUTH_URL` do repositório. Para criar, com a org já conectada na Salesforce CLI (a URL vai direto da CLI para o GitHub, sem aparecer na tela):

```bash
sf org display --target-org novatech --verbose --json | python -c "import json,sys; print(json.load(sys.stdin)['result']['sfdxAuthUrl'], end='')" | gh secret set SF_AUTH_URL -R amaral-code/crm-service-cloud-security
```

Sem o segredo, o workflow avisa e não falha, e por isso aparece como sucesso sem ter feito nada. **Hoje o segredo não existe.**

## Estrutura

```
force-app/main/default/
  objects/            OWD dos 4 objetos; 9 campos e 1 regra do caso
  standardValueSets/  status, prioridade, tipo e origem do caso
  queues/ assignmentRules/ escalationRules/
  flows/ quickActions/ layouts/   pesquisa de satisfação
  roles/ profiles/ permissionsets/ sharingRules/
  reports/ dashboards/            pasta NovaTech Suporte
atendimento/          usuários, carga dos chamados e matriz de acesso (Salesforce CLI)
docs/                 especificação, matriz e varredura de acesso, decisões e runbook
tests/                metadados, regra de atribuição contra o XML, carga e matriz
```

## Licença

MIT
