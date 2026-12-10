# Decisões

Cada decisão traz as alternativas que foram consideradas, o que se ganha e o que se paga. No fim, os desvios: o que saiu diferente do plano e como foi resolvido.

## 1. OWD privado nos 4 objetos, e abrir pelo papel e por regra

| Alternativa | A favor | Contra |
| --- | --- | --- |
| Manter o padrão público e esconder por layout | nada a recalcular | esconder do layout não é segurança: relatório, busca e API continuam vendo |
| Privado só em Oportunidade | o que mais vaza (valor) fica fechado | o suporte continuaria vendo o lead e o caso de todo mundo |
| **Privado em Conta, Oportunidade, Lead e Caso** (escolhida) | ninguém vê nada que o papel, a regra ou o "ver tudo" não abram; cada abertura tem nome | o OWD privado recalcula o compartilhamento da org inteira (na primeira vez, `objects/` vai sozinho e espera o recálculo); todo acesso novo precisa de um motivo escrito |

## 2. Perfil mínimo + conjunto de permissões, não perfil completo

O perfil dá o acesso de base por função (19 ou 20 permissões de sistema, contra 50 do Usuário Padrão; sem API, sem Setup, ninguém apaga). Os campos vêm de conjuntos de permissões.

- **Alternativa:** um perfil por função com tudo dentro. É como a maioria das orgs antigas funciona, e é por isso que elas viram 40 perfis clonados. A Salesforce também aponta o conjunto de permissões como o lugar das permissões de campo.
- **Custo:** o acesso de uma pessoa é a **soma** do perfil e de todos os conjuntos dela, e **permissão no Salesforce só soma**. O perfil de vendas dizia "Assinatura: ler"; o conjunto `NovaTech_Vendas` do projeto 02 dava criar, editar e apagar, e valia o maior. Por isso a matriz pergunta à org o acesso somado, e não lê o perfil.

## 3. Vendedor lê o caso pelo papel, não por regra de compartilhamento

Uma regra "casos para Vendas" abriria todo caso do suporte para todo vendedor. O acesso a casos do papel (leitura) abre só os casos das contas que o vendedor já vê. Custo: depende da conta ser do vendedor; caso de conta de outro dono não aparece para ele, de propósito.

## 4. Suporte lê a conta sem o MRR

O atendente precisa do porte, do plano e da situação do cliente; quanto o cliente paga muda o atendimento sem que ninguém tenha decidido isso. O MRR fica fora do conjunto `NovaTech_Suporte`, e a regra `Contas_para_o_Suporte` abre a conta sem as oportunidades. Alternativa descartada: Shield ou criptografia de campo, para um problema que é de permissão.

## 5. A segurança é provada pela org, e de dois jeitos

| Alternativa | A favor | Contra |
| --- | --- | --- |
| Print das telas de cada usuário | fácil de mostrar | não se repete, não pega mudança, ninguém confere |
| "Fazer login como" e clicar | é o que o usuário vê | manual, e exige liberar o login como para o administrador |
| Teste Apex com `System.runAs` | roda no deploy | cria registros de teste e não enxerga os dados reais nem os conjuntos atribuídos de verdade |
| **Perguntar à org: `UserRecordAccess`, `ObjectPermissions`, `FieldPermissions`** (escolhida) | só lê; vê o acesso somado de verdade, nos registros reais | pergunta só o que se escreveu |

Daí as duas peças: a **matriz** (34 perguntas com o esperado da especificação; sai com 1 se alguma não bater) e a **varredura** (tudo o que 5 pessoas podem nos 8 objetos da NovaTech, sem esperado; serve para o diff mostrar o que outro projeto abriu sem ninguém perguntar).

## 6. Fila prioritária antes do tipo na regra de atribuição

O problema medido era a prioridade não mudar nada (urgente com mediana de 11,7 h, baixa com 8,9 h). A regra põe o urgente na fila prioritária antes de olhar o tipo. Alternativa: filas por tipo com prioridade como ordenação dentro da fila; resolveria a ordem, não quem pega. Custo: um urgente de cobrança vai para quem não é do financeiro.

## 7. Escalonamento e pesquisa sem Omni-Channel, Entitlements nem Surveys

| Alternativa | Por que não |
| --- | --- |
| Omni-Channel (roteamento por capacidade) | licença e configuração de presença para um time de 6 pessoas |
| Entitlements e Milestones (SLA nativo) | resolveriam o SLA com marcos e violação; ficam como evolução. Aqui o SLA é fórmula, e o escalonamento é a regra padrão |
| Salesforce Surveys | a pesquisa sai por e-mail para o cliente; a NovaTech registra a nota que o atendente colhe na ligação |

Custo: o SLA não desconta horário comercial; 8 horas são 8 horas corridas.

## 8. Membro de fila por papel

Atendente e supervisor entram na fila pelo papel, não pelo nome. Quem entra no time já está na fila, e o metadado não tem e-mail de ninguém. É a mesma decisão que corrigiu as filas vazias do projeto 02.

## 9. Leitura de campos de outros projetos: o conjunto é de quem cria o campo

A diretoria lê todos os campos. Quando o projeto 14 criou os campos de score, só os vendedores ganharam a leitura. Pôr os campos no `NovaTech_Diretoria` daqui faria o deploy deste projeto falhar numa org sem o 14. Escolhido: a diretoria recebe o conjunto `NovaTech_Score_Leitura` do projeto 14 quando ele existe na org (`usuarios.atribuicoes`). Custo: um projeto novo com campo novo precisa entrar nessa lista; a varredura mostra quando falta.

## Desvios

| O que aconteceu | Como apareceu | O que foi feito |
| --- | --- | --- |
| Pela REST, a regra de atribuição roda também na atualização | o caso voltava à fila a cada edição | integração manda `Sforce-Auto-Assign: false` |
| O retrieve trouxe as regras de exemplo da org, com o e-mail do administrador | diff do retrieve | o manifesto lista as regras pelo nome; teste barra o contêiner |
| O relatório arredondava a nota média para a escala do campo | 3,46 virava 3 | fórmula de resumo com 2 casas |
| O Salesforce liga 2 permissões em todo perfil | retrieve do perfil | o teste lista a permissão exata de cada perfil |
| **O vendedor mudava o MRR, o status e apagava assinatura** | matriz de 10/12/2026: 23 de 28 | o conjunto `NovaTech_Vendas` (projeto 02) somava escrita ao "ler" do perfil; passou a só ler, com teste nos dois projetos; implantado, e a matriz deu 34 de 34 |
| **O vendedor editava a chave da migração, a data de entrada na etapa, a marca do alerta de parada e as entradas do score** | varredura de 10/12/2026: 23 de 34 na matriz com as perguntas novas | 10 campos só leitura no `NovaTech_Vendas`; os Flows que gravam as datas rodam no contexto do sistema |
| **O atendente editava a abertura do caso, base do SLA** | a mesma varredura | abertura, fechamento e chave só leitura no `NovaTech_Suporte` |
| **A diretoria não lia faixa e motivos do score** | a mesma matriz | decisão 9 |
| O deploy contínuo nunca rodou | o segredo `SF_AUTH_URL` não existe; o job pula e aparece como sucesso | documentado; criar o segredo é do dono da org |
