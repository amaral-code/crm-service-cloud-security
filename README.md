# Atendimento e segurança da org no Salesforce · NovaTech

[![CI](https://github.com/amaral-code/crm-service-cloud-security/actions/workflows/ci.yml/badge.svg)](https://github.com/amaral-code/crm-service-cloud-security/actions/workflows/ci.yml) [![Release](https://github.com/amaral-code/crm-service-cloud-security/actions/workflows/release.yml/badge.svg)](https://github.com/amaral-code/crm-service-cloud-security/actions/workflows/release.yml) [![Versão](https://img.shields.io/github/v/release/amaral-code/crm-service-cloud-security)](https://github.com/amaral-code/crm-service-cloud-security/releases)

[English below](#english)

Módulo de atendimento (Service Cloud) e modelo de segurança da org da NovaTech para três times: **Vendas, Suporte e Diretoria**. Tudo em código: filas, regras de atribuição e escalonamento, pesquisa de satisfação em Flow, OWD, papéis, perfis, conjuntos de permissões e regras de compartilhamento. É o projeto 04 da série: roda na org do [CRM de vendas](https://github.com/amaral-code/crm-sales-cloud-b2b) (02), com os dados migrados pelo [projeto 03](https://github.com/amaral-code/crm-data-migration) e os chamados do [gerador](https://github.com/amaral-code/novatech-data-generator) (01).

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

**Segurança provada pela própria org**, não por print ([`docs/matriz-de-acesso.md`](docs/matriz-de-acesso.md)): `UserRecordAccess` responde, para um usuário e um registro, se ele lê e se edita; objetos e campos saem das permissões dos conjuntos do usuário. **22 de 22 perguntas batem com a especificação**, entre elas:

| Pergunta | Na org |
| --- | --- |
| Vendedor vê a oportunidade do colega do **mesmo papel**? | não |
| Vendedor lê o caso da conta dele? E o da conta de outro? | sim; não |
| Atendente lê a conta do cliente? E a oportunidade? E o MRR? | sim; não; não |
| Atendente edita o caso do colega? Supervisor, o do atendente? | sim; sim |
| Diretoria lê qualquer oportunidade? Edita? | sim; não |

**Atendimento**, com os 2.133 chamados carregados (0 falhas, sem criar nenhuma tarefa de pesquisa):

| Prioridade | SLA | Cumprido | Mediana |
| --- | ---: | ---: | ---: |
| Urgente | 8 h | **30,2%** | 11,7 h |
| Alta | 16 h | 67,2% | 10,3 h |
| Média | 24 h | 86,2% | 9,3 h |
| Baixa | 48 h | 97,0% | 8,9 h |

Esse é o ponto de partida que a fila prioritária e o escalonamento atacam. Satisfação: 1.292 notas, média **3,49** (de 3,46 em cobrança e erro a 3,53 em desempenho).

Testado na org: urgente de cobrança foi para a fila prioritária (a prioridade venceu o tipo); alta, média e baixa foram para financeiro, técnico e geral; resolvido sem nota criou a tarefa da pesquisa uma vez só; nota 2 criou a tarefa de alta prioridade para o supervisor. O **escalonamento** foi provado com uma entrada temporária de 30 minutos (o mínimo do Salesforce), só para um caso de assunto "Teste de escalonamento": o caso saiu de Suporte geral e foi para Suporte prioritário sozinho, **33 minutos depois de aberto**, marcado como escalado. A entrada de teste saiu da regra logo depois, e os casos de teste foram apagados.

**O que apareceu no caminho, e ficou com teste ou documentado:**

1. **Pela REST, a regra de atribuição roda também na atualização**, e devolvia o caso à fila a cada edição. Integração que atualiza caso precisa mandar `Sforce-Auto-Assign: false`.
2. O retrieve das regras trazia as regras de exemplo da org, que apontam para o administrador pelo e-mail. O manifesto lista as regras pelo nome, e um teste barra o contêiner.
3. O retrieve de um objeto padrão traz o objeto inteiro; o `.forceignore` guarda só o OWD e os campos deste projeto.
4. O relatório arredondava a nota média para a escala do campo (3,46 virava 3); a média sai de uma fórmula de resumo com 2 casas.
5. O Salesforce liga sozinho 2 permissões em todo perfil (ler Knowledge, abrir console). O teste lista a permissão exata de cada perfil, para nada entrar escondido.
6. A origem do caso ficou **sem valor padrão**: o gerador não registra o canal, e um padrão marcaria os 2.133 casos migrados como e-mail.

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
python -m atendimento acesso --org novatech   # docs/matriz-de-acesso.md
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

Sem o segredo, o workflow avisa e não falha.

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
docs/                 especificação e matriz de acesso
tests/                metadados, regra de atribuição contra o XML, carga e matriz
```

---

## English

Service Cloud module and org security model for NovaTech's three teams: **Sales, Support and Leadership**, fully as code. Project 04 of a series; it runs on the [sales CRM](https://github.com/amaral-code/crm-sales-cloud-b2b) org with the data migrated by [project 03](https://github.com/amaral-code/crm-data-migration).

**Problem.** In 2,133 support tickets, urgent ones take longer than low-priority ones (median 11.7 h vs 8.9 h): only **30.2% of urgent cases** are solved within 8 hours. 193 ratings are 1 or 2 and nobody calls back. And with public org-wide defaults, every user sees everything: reps open each other's opportunities and support sees what each customer pays.

**Solution.** SLA per priority (8/16/24/48 h) in formula fields; 4 queues with an assignment rule that puts **priority before type**; escalation when a case passes its SLA; a satisfaction survey in 3 Flows (screen action, survey task on resolution, high-priority task for the supervisor on a 1 or 2 rating). Security: **private OWD** on Account, Opportunity, Lead and Case; 10 roles; 3 least-privilege profiles (**19 or 20 permissions vs 50** for Standard User, no API, no Setup); permission sets where support edits cases and reads accounts **without MRR**; 2 sharing rules; reps read the cases of **their own accounts** through the role, not a rule that would open every case to every rep; 24 users.

**Result.** Access is proven by the org itself: `UserRecordAccess`, `ObjectPermissions` and `FieldPermissions` answer **22 of 22 access questions as specified** (a rep cannot see a peer's opportunity; an agent reads the account but not its opportunities or MRR; leadership reads everything and edits nothing). 2,133 cases loaded with zero failures and no survey tasks; baseline SLA met in 30.2% (urgent) to 97.0% (low) of cases; average rating 3.49. Along the way: REST runs case assignment rules on updates unless `Sforce-Auto-Assign: false` is sent; retrieving rule containers pulled the org's sample rules (with the admin's e-mail); reports rounded averages to the field's scale; Salesforce silently enables 2 permissions on every profile. Escalation was proven with a temporary 30-minute entry limited to a test case, which moved to the priority queue on its own 33 minutes after creation. Each finding has a test or is documented.

## Licença · License

MIT
