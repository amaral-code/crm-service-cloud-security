# Runbook

O que fazer quando o atendimento ou a segurança da org saem do esperado. Os comandos rodam na raiz do repositório, com a org autenticada como `novatech`.

## A segurança ainda é a da especificação?

```bash
python -m atendimento acesso --org novatech      # 28 perguntas; sai com 1 se alguma não bater
python -m atendimento varredura --org novatech   # tudo o que 5 pessoas podem nos 8 objetos
git diff docs/
```

Rode depois de **qualquer** deploy de outro projeto nesta org: permissão no Salesforce só soma, e um conjunto novo pode abrir o que o perfil fecha.

**Se a matriz não bater**, ache quem dá o acesso:

```bash
sf data query --target-org novatech --query "SELECT Parent.Name, Parent.Profile.Name, PermissionsEdit, PermissionsDelete FROM ObjectPermissions WHERE SobjectType = 'Assinatura__c' AND PermissionsEdit = true"
sf data query --target-org novatech --query "SELECT Parent.Name, PermissionsEdit FROM FieldPermissions WHERE Field = 'Account.MRR_Ativo__c'"
```

Corrija no repositório dono do conjunto (o nome diz: `NovaTech_Vendas` é do projeto 02, `NovaTech_Score_*` do 14, `NovaTech_Cotacao` do 30), com teste, e rode a matriz de novo. **Não** tire a permissão pelo Setup: o próximo deploy a devolve.

**Se a varredura mudou e a matriz não**, alguém abriu algo que ninguém perguntou. Decida se é para ficar; se for, escreva a pergunta na matriz (`atendimento/acesso.py`, `CASOS`).

## Usuário não vê o que deveria

1. O papel dele está certo? `SELECT UserRole.Name, Profile.Name FROM User WHERE FederationIdentifier = '...'`
2. Ele tem os conjuntos do time? `python -m atendimento usuarios --org novatech` atribui o que falta, inclusive a leitura do score para a diretoria.
3. O registro: `SELECT HasReadAccess, HasEditAccess FROM UserRecordAccess WHERE UserId = '...' AND RecordId = '...'` diz o acesso somado. Se for "não", é OWD, papel ou regra; se for "sim" e ele não vê o campo, é permissão de campo.

## OWD ou papel novo não aplicou

Mudar o OWD dispara o recálculo do compartilhamento, que roda em segundo plano. Enquanto ele não termina, deploy de papel ou regra falha. Em **Setup > Configurações de compartilhamento** aparece o andamento; espere e implante de novo.

## Caso voltando para a fila sozinho

Integração que atualiza caso pela REST precisa mandar `Sforce-Auto-Assign: false`; sem isso, a regra de atribuição roda de novo a cada edição.

## Caso urgente não escalou

1. A regra `Escalonamento_por_SLA` está ativa? Confira em Setup > Regras de escalonamento.
2. O caso está aberto e passou do `Prazo_do_SLA__c`? O escalonamento roda pela data de abertura do caso no Salesforce.
3. Para provar de novo sem esperar 8 horas: uma entrada temporária de 30 minutos (o mínimo) só para o assunto "Teste de escalonamento", um caso de teste, conferir depois de 30 a 60 minutos, e tirar a entrada e o caso.

## Pesquisa não criou tarefa

Os dois Flows acionados por registro ignoram quem tem o `Modo_Migracao`. Se quem resolveu o caso tem o conjunto `NovaTech_Migracao`, nenhuma tarefa nasce:

```bash
sf data query --target-org novatech --query "SELECT Assignee.Name FROM PermissionSetAssignment WHERE PermissionSet.Name = 'NovaTech_Migracao'"
```

## Deploy pelo GitHub Actions não implanta

O job pula e aparece como sucesso enquanto o segredo `SF_AUTH_URL` não existir. Criar o segredo é do dono da org (comando no README, seção CI/CD).
