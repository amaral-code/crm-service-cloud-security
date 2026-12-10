# Varredura de acesso

Perguntado à org em 10/12/2026 por `python -m atendimento varredura`. A matriz responde as perguntas da especificação; esta lista **tudo** o que cada pessoa pode fazer nos objetos da NovaTech, para aparecer no diff o que outro projeto abriu sem ninguém perguntar.

L lê, C cria, E edita, A apaga, Vt vê todos, Mt modifica todos.

| Objeto | atendente | supervisor | vendedor | diretor comercial | CEO |
| --- | :---: | :---: | :---: | :---: | :---: |
| Account | L | L | LCE | LVt | LVt |
| Contact | LE | LE | LCE | LVt | LVt |
| Lead | nada | nada | LCE | LVt | LVt |
| Opportunity | nada | nada | LCE | LVt | LVt |
| Case | LCE | LCE | L | LVt | LVt |
| Assinatura__c | L | L | LCEA | LVt | LVt |
| Quote | nada | nada | nada | LCE | nada |
| Product2 | L | L | L | L | L |

## Campos customizados

| Campo | atendente | supervisor | vendedor | diretor comercial | CEO |
| --- | :---: | :---: | :---: | :---: | :---: |
| `Account.ID_NovaTech__c` | não lê | não lê | edita | lê | lê |
| `Account.MRR_Ativo__c` | não lê | não lê | lê | lê | lê |
| `Account.Plano__c` | lê | lê | edita | lê | lê |
| `Account.Porte_da_Empresa__c` | lê | lê | edita | lê | lê |
| `Account.Situacao_do_Cliente__c` | lê | lê | edita | lê | lê |
| `Assinatura__c.Fim__c` | lê | lê | edita | lê | lê |
| `Assinatura__c.ID_NovaTech__c` | não lê | não lê | edita | lê | lê |
| `Assinatura__c.Inicio__c` | lê | lê | edita | lê | lê |
| `Assinatura__c.MRR__c` | não lê | não lê | edita | lê | lê |
| `Assinatura__c.Oportunidade__c` | não lê | não lê | edita | lê | lê |
| `Assinatura__c.Produto__c` | lê | lê | edita | lê | lê |
| `Assinatura__c.Status__c` | lê | lê | edita | lê | lê |
| `Case.Aberto_em__c` | edita | edita | lê | lê | lê |
| `Case.Comentario_da_Pesquisa__c` | edita | edita | lê | lê | lê |
| `Case.Fechado_em__c` | edita | edita | lê | lê | lê |
| `Case.Horas_ate_Resolver__c` | lê | lê | lê | lê | lê |
| `Case.ID_NovaTech__c` | edita | edita | lê | lê | lê |
| `Case.Nota_de_Satisfacao__c` | edita | edita | lê | lê | lê |
| `Case.Pesquisa_Respondida_em__c` | edita | edita | lê | lê | lê |
| `Case.Prazo_do_SLA__c` | lê | lê | lê | lê | lê |
| `Case.Situacao_do_SLA__c` | lê | lê | lê | lê | lê |
| `Contact.ID_NovaTech__c` | não lê | não lê | edita | lê | lê |
| `Contact.Membership_Number__c` | lê | lê | lê | lê | lê |
| `Lead.Emails_Abertos__c` | não lê | não lê | edita | lê | lê |
| `Lead.Faixa_do_Score__c` | não lê | não lê | lê | não lê | não lê |
| `Lead.ID_NovaTech__c` | não lê | não lê | edita | lê | lê |
| `Lead.Motivos_do_Score__c` | não lê | não lê | lê | não lê | não lê |
| `Lead.Participou_de_Webinar__c` | não lê | não lê | edita | lê | lê |
| `Lead.Pediu_Demonstracao__c` | não lê | não lê | edita | lê | lê |
| `Lead.Porte_da_Empresa__c` | não lê | não lê | edita | lê | lê |
| `Lead.Score_Calculado_em__c` | não lê | não lê | lê | não lê | não lê |
| `Lead.Score_do_Lead__c` | não lê | não lê | lê | lê | lê |
| `Lead.Visitas_ao_Site__c` | não lê | não lê | edita | lê | lê |
| `Opportunity.Alerta_Parada_Enviado_em__c` | não lê | não lê | edita | lê | lê |
| `Opportunity.Dias_na_Etapa_Atual__c` | não lê | não lê | lê | lê | lê |
| `Opportunity.Entrou_na_Etapa_em__c` | não lê | não lê | edita | lê | lê |
| `Opportunity.ID_NovaTech__c` | não lê | não lê | edita | lê | lê |
| `Opportunity.Motivo_da_Perda__c` | não lê | não lê | edita | lê | lê |
| `Quote.Desconto_Aprovado_Ate__c` | não lê | não lê | não lê | lê | não lê |
| `Quote.Desconto_Maximo__c` | não lê | não lê | não lê | lê | não lê |

## Conjuntos de permissões atribuídos

- atendente: NovaTech_Suporte
- supervisor: NovaTech_Suporte
- vendedor: NovaTech_Atendimento_Leitura, NovaTech_Score_Leitura, NovaTech_Vendas
- diretor comercial: NovaTech_Cotacao, NovaTech_Diretoria
- CEO: NovaTech_Diretoria
