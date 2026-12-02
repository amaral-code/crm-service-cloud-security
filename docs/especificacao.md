# Especificação: atendimento e segurança da org da NovaTech

Módulo de atendimento (Service Cloud) e modelo de segurança para os três times: **Vendas, Suporte e Diretoria**. Roda na mesma org do [CRM de vendas](https://github.com/amaral-code/crm-sales-cloud-b2b) (projeto 02), já com os dados migrados pelo [projeto 03](https://github.com/amaral-code/crm-data-migration).

## 0. O problema que o desenho resolve

Nos 2.133 chamados do gerador, **o urgente demora mais que o de prioridade baixa** (mediana de 11,7 h contra 8,9 h): hoje a prioridade não muda nada no atendimento. E qualquer pessoa da org vê tudo: o vendedor lê a oportunidade do colega, o suporte vê quanto cada cliente paga.

## 1. Casos

### Listas padrão

| Campo | Valores |
| --- | --- |
| Status (`CaseStatus`) | Novo (padrão), Em atendimento, Aguardando cliente, Escalado, **Resolvido** (fechado) |
| Prioridade (`CasePriority`) | Urgente, Alta, Média (padrão), Baixa |
| Tipo (`CaseType`) | Cobrança, Usabilidade, Desempenho, Integração, Erro: as 5 categorias do gerador |
| Origem (`CaseOrigin`) | E-mail, Telefone, Portal, Chat; sem padrão: o gerador não registra o canal, e um padrão marcaria os 2.133 casos migrados como e-mail |

### Campos

| Rótulo | Nome de API | Tipo | Observação |
| --- | --- | --- | --- |
| ID NovaTech | `ID_NovaTech__c` | Texto(20), id externo e único | chave da carga (`TIC-000001`) |
| Aberto em | `Aberto_em__c` | Data/hora | a carga grava a abertura real; `CreatedDate` não aceita carga |
| Fechado em | `Fechado_em__c` | Data/hora | idem para o fechamento |
| Prazo do SLA | `Prazo_do_SLA__c` | Fórmula (data/hora) | abertura + 8 h (Urgente), 16 h (Alta), 24 h (Média) ou 48 h (Baixa) |
| Horas até resolver | `Horas_ate_Resolver__c` | Fórmula (número, 1 casa) | só para caso fechado |
| Situação do SLA | `Situacao_do_SLA__c` | Fórmula (texto) | Cumprido · Estourado (fechados); No prazo · Estourado (abertos) |
| Nota de satisfação | `Nota_de_Satisfacao__c` | Número(1, 0) | 1 a 5 (regra de validação) |
| Comentário da pesquisa | `Comentario_da_Pesquisa__c` | Área de texto (255) | |
| Pesquisa respondida em | `Pesquisa_Respondida_em__c` | Data | |

Abertura e fechamento usam o campo da carga e, sem ele, `CreatedDate` e `ClosedDate`: o mesmo cuidado do `Entrou_na_Etapa_em__c` do projeto 02.

## 2. Filas, atribuição e escalonamento

| Fila | Recebe |
| --- | --- |
| `Suporte_Prioritario` | todo caso **Urgente** e todo caso escalado |
| `Suporte_Financeiro` | Cobrança |
| `Suporte_Tecnico` | Integração, Erro e Desempenho |
| `Suporte_Geral` | o resto (Usabilidade) |

Membros por **papel** (Atendente e Supervisor de suporte), não por pessoa: entrar no time já coloca a pessoa na fila.

**Regra de atribuição** `Atribuicao_por_Prioridade_e_Tipo` (ativa), na ordem acima: a prioridade vem antes do tipo, porque é ela que está sendo ignorada hoje.

**Regra de escalonamento** `Escalonamento_por_SLA` (ativa): caso aberto que passa do prazo da sua prioridade vai para `Suporte_Prioritario`, 24 horas por dia.

## 3. Pesquisa de satisfação (Flow)

| Flow | Tipo | O que faz |
| --- | --- | --- |
| `Pesquisa_de_Satisfacao` | de tela, botão **Registrar satisfação** no caso | nota de 1 a 5 e comentário; grava no caso com a data |
| `Pedir_Pesquisa_de_Satisfacao` | acionado por registro, depois de salvar | caso **muda para** Resolvido sem nota: tarefa "Aplicar a pesquisa de satisfação" para o dono, em 1 dia |
| `Alerta_de_Nota_Baixa` | acionado por registro, depois de salvar | nota **muda para** 1 ou 2: tarefa "Ligar para o cliente insatisfeito" para o supervisor de suporte, prioridade alta |

Os dois acionados por registro respeitam o `Modo_Migracao` do projeto 02: a carga dos 2.133 chamados não cria tarefa.

## 4. Segurança

### Padrão da org (OWD)

| Objeto | Antes | Depois |
| --- | --- | --- |
| Conta | Leitura/gravação pública | **Privado** |
| Oportunidade | Leitura/gravação pública | **Privado** |
| Lead | Leitura/gravação pública | **Privado** |
| Caso | Leitura/gravação pública | **Privado** |
| Contato | Controlado pelo pai | Controlado pelo pai |

### Hierarquia de papéis

```
CEO
├── Diretor comercial
│   └── Gerente comercial
│       ├── Vendedores Norte
│       ├── Vendedores Nordeste
│       ├── Vendedores Centro-Oeste
│       └── Vendedores Sul
└── Diretor de atendimento
    └── Supervisor de suporte
        └── Atendente de suporte
```

Quem está acima vê o que é de quem está abaixo. Vendedor de uma região não vê a da outra.

### Perfis (acesso de base, por função)

| Objeto | NovaTech Vendas | NovaTech Suporte | NovaTech Diretoria |
| --- | --- | --- | --- |
| Conta, Contato | criar, ler, editar | ler (contato: editar) | ler, **ver tudo** |
| Lead, Oportunidade | criar, ler, editar | **sem acesso** | ler, ver tudo |
| Caso | ler | criar, ler, editar | ler, ver tudo |
| Assinatura | ler | ler | ler, ver tudo |

### Conjuntos de permissões (campos)

| Conjunto | Para | Campos |
| --- | --- | --- |
| `NovaTech_Vendas` (projeto 02) | Vendas | campos de venda |
| `NovaTech_Suporte` | Suporte | campos de caso (editar); porte, plano e situação da conta (ler). **Sem MRR**: o suporte atende sem saber quanto o cliente paga |
| `NovaTech_Atendimento_Leitura` | Vendas | campos de caso, só leitura |
| `NovaTech_Diretoria` | Diretoria | todos os campos NovaTech, só leitura |

### Regras de compartilhamento

| Regra | De | Para | Acesso |
| --- | --- | --- | --- |
| `Contas_para_o_Suporte` (Conta) | Diretor comercial e abaixo | Diretor de atendimento e abaixo | leitura (casos e contatos: leitura; oportunidades: nenhum) |
| `Casos_entre_Atendentes` (Caso) | Atendente de suporte | Atendente de suporte | leitura e gravação: um cobre o outro |

O vendedor lê os casos **das contas dele**, pelo acesso a casos do papel (leitura), e não por regra: uma regra "casos para vendas" abriria todo caso do suporte para todo vendedor, mais do que o trabalho pede. O mesmo vale para a oportunidade: o papel do suporte tem acesso nenhum às oportunidades das contas.

## 5. Usuários

Os 15 vendedores do projeto 03 vão para o perfil NovaTech Vendas e para o papel da região deles. Novos (fictícios, e-mail `.example`): CEO, diretor comercial, diretor de atendimento, supervisor de suporte e 5 atendentes.

## 6. Relatórios e painel

Pasta **NovaTech Suporte**: SLA por prioridade, satisfação por categoria, casos por atendente, casos abertos por fila. Painel **Painel do suporte**.

## 7. Prova

A segurança é provada por consulta, não por print: `UserRecordAccess` diz, para um usuário e um registro, se ele lê e se edita. A matriz de acesso (`docs/matriz-de-acesso.md`) sai de uma combinação fixa de usuário × registro e precisa bater com o esperado.
