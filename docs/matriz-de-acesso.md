# Matriz de acesso

Perguntado à org em 10/12/2026 por `python -m atendimento acesso`: `UserRecordAccess` para registros, `ObjectPermissions` e `FieldPermissions` (dos conjuntos do usuário, inclusive o do perfil) para objetos e campos.

**23 de 34 batem com a especificação.**

| Pergunta | Usuário | Esperado | Na org | Bate |
| --- | --- | --- | --- | :---: |
| Vendedor edita a própria oportunidade | Pietra Rezende (vendas, Norte) | edita | edita | sim |
| Vendedor não vê a oportunidade de outra região | Pietra Rezende (vendas, Norte) | não lê | não lê | sim |
| Vendedor não vê a do colega do mesmo papel | Pietra Rezende (vendas, Norte) | não lê | não lê | sim |
| Vendedor lê o caso da conta dele (pelo papel) | Pietra Rezende (vendas, Norte) | lê | lê | sim |
| Vendedor não vê o caso da conta de outro | Pietra Rezende (vendas, Norte) | não lê | não lê | sim |
| Diretor comercial lê qualquer oportunidade, sem editar | Ricardo Teixeira (diretor comercial) | lê | lê | sim |
| CEO lê qualquer caso | Marina Albuquerque (CEO) | lê | lê | sim |
| Atendente lê a conta do cliente (regra), sem editar | Bruna Costa (atendente) | lê | lê | sim |
| Atendente não vê oportunidade | Bruna Costa (atendente) | não lê | não lê | sim |
| Atendente edita o próprio caso | Bruna Costa (atendente) | edita | edita | sim |
| Atendente edita o caso do colega (regra entre atendentes) | Bruna Costa (atendente) | edita | edita | sim |
| Supervisor edita o caso do atendente (hierarquia) | Fernando Lopes (supervisor) | edita | edita | sim |
| Diretora de atendimento lê o caso, sem editar | Patrícia Moura (diretora de atendimento) | lê | lê | sim |
| Perfil de suporte não abre oportunidade | Bruna Costa (atendente) | não lê | não lê | sim |
| Perfil de suporte não abre lead | Bruna Costa (atendente) | não lê | não lê | sim |
| Perfil de vendas não edita caso | Pietra Rezende (vendas, Norte) | lê | lê | sim |
| Perfil da diretoria não edita conta | Ricardo Teixeira (diretor comercial) | lê | lê | sim |
| Suporte não vê o MRR da conta | Bruna Costa (atendente) | não lê | não lê | sim |
| Vendas vê o MRR da conta | Pietra Rezende (vendas, Norte) | lê | lê | sim |
| Diretoria vê o MRR, sem editar | Marina Albuquerque (CEO) | lê | lê | sim |
| Suporte edita a nota de satisfação | Bruna Costa (atendente) | edita | edita | sim |
| Vendas lê a nota de satisfação, sem editar | Pietra Rezende (vendas, Norte) | lê | lê | sim |
| Vendedor não muda o MRR da assinatura | Pietra Rezende (vendas, Norte) | lê | edita | **não** |
| Vendedor não muda o status da assinatura | Pietra Rezende (vendas, Norte) | lê | edita | **não** |
| Vendedor não apaga assinatura | Pietra Rezende (vendas, Norte) | não apaga | apaga | **não** |
| Ninguém do suporte apaga caso | Fernando Lopes (supervisor) | não apaga | não apaga | sim |
| Vendedor não muda a chave da migração | Pietra Rezende (vendas, Norte) | lê | edita | **não** |
| Vendedor não muda a data de entrada na etapa | Pietra Rezende (vendas, Norte) | lê | edita | **não** |
| Vendedor não apaga a marca do alerta de parada | Pietra Rezende (vendas, Norte) | lê | edita | **não** |
| Vendedor não muda as entradas do score | Pietra Rezende (vendas, Norte) | lê | edita | **não** |
| Atendente não muda a abertura do caso (base do SLA) | Bruna Costa (atendente) | lê | edita | **não** |
| Atendente não muda a chave da migração do caso | Bruna Costa (atendente) | lê | edita | **não** |
| Diretoria lê os motivos do score do lead | Ricardo Teixeira (diretor comercial) | lê | não lê | **não** |
| Diretoria lê a faixa do score do lead | Ricardo Teixeira (diretor comercial) | lê | não lê | **não** |
