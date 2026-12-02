"""Matriz de acesso: quem lê e quem edita o quê, perguntado à própria org.

- registro: `UserRecordAccess` (soma OWD, papéis, regras de compartilhamento e "ver tudo")
- objeto e campo: `ObjectPermissions` e `FieldPermissions` dos conjuntos do usuário, incluindo o
  conjunto que pertence ao perfil (todo perfil tem um por baixo)

Cada linha tem o esperado pela especificação. A matriz só serve se o real bater com ele.
"""
from dataclasses import dataclass
from datetime import date
from pathlib import Path

from .cli import consulta


@dataclass(frozen=True)
class Caso:
    pergunta: str
    usuario: str          # FederationIdentifier
    alvo: str             # chave para achar o registro, ou "obj:Objeto" ou "campo:Objeto.Campo"
    esperado: str         # "edita", "lê", "não lê"


VENDEDOR_NORTE, COLEGA_NORTE, VENDEDOR_SUL = "REP-000005", "REP-000009", "REP-000004"
CASOS = [
    Caso("Vendedor edita a própria oportunidade", VENDEDOR_NORTE, "op:" + VENDEDOR_NORTE, "edita"),
    Caso("Vendedor não vê a oportunidade de outra região", VENDEDOR_NORTE, "op:" + VENDEDOR_SUL, "não lê"),
    Caso("Vendedor não vê a do colega do mesmo papel", VENDEDOR_NORTE, "op:" + COLEGA_NORTE, "não lê"),
    Caso("Vendedor lê o caso da conta dele (pelo papel)", VENDEDOR_NORTE, "caso_da_conta:" + VENDEDOR_NORTE, "lê"),
    Caso("Vendedor não vê o caso da conta de outro", VENDEDOR_NORTE, "caso_da_conta:" + VENDEDOR_SUL, "não lê"),
    Caso("Diretor comercial lê qualquer oportunidade, sem editar", "NT-DIR-02", "op:" + VENDEDOR_SUL, "lê"),
    Caso("CEO lê qualquer caso", "NT-DIR-01", "caso_de:NT-SUP-04", "lê"),
    Caso("Atendente lê a conta do cliente (regra), sem editar", "NT-SUP-04", "conta:" + VENDEDOR_SUL, "lê"),
    Caso("Atendente não vê oportunidade", "NT-SUP-04", "op:" + VENDEDOR_SUL, "não lê"),
    Caso("Atendente edita o próprio caso", "NT-SUP-04", "caso_de:NT-SUP-04", "edita"),
    Caso("Atendente edita o caso do colega (regra entre atendentes)", "NT-SUP-04", "caso_de:NT-SUP-06", "edita"),
    Caso("Supervisor edita o caso do atendente (hierarquia)", "NT-SUP-01", "caso_de:NT-SUP-04", "edita"),
    Caso("Diretora de atendimento lê o caso, sem editar", "NT-DIR-03", "caso_de:NT-SUP-04", "lê"),
    Caso("Perfil de suporte não abre oportunidade", "NT-SUP-04", "obj:Opportunity", "não lê"),
    Caso("Perfil de suporte não abre lead", "NT-SUP-04", "obj:Lead", "não lê"),
    Caso("Perfil de vendas não edita caso", VENDEDOR_NORTE, "obj:Case", "lê"),
    Caso("Perfil da diretoria não edita conta", "NT-DIR-02", "obj:Account", "lê"),
    Caso("Suporte não vê o MRR da conta", "NT-SUP-04", "campo:Account.MRR_Ativo__c", "não lê"),
    Caso("Vendas vê o MRR da conta", VENDEDOR_NORTE, "campo:Account.MRR_Ativo__c", "lê"),
    Caso("Diretoria vê o MRR, sem editar", "NT-DIR-01", "campo:Account.MRR_Ativo__c", "lê"),
    Caso("Suporte edita a nota de satisfação", "NT-SUP-04", "campo:Case.Nota_de_Satisfacao__c", "edita"),
    Caso("Vendas lê a nota de satisfação, sem editar", VENDEDOR_NORTE, "campo:Case.Nota_de_Satisfacao__c", "lê"),
]


def _nivel(le: bool, edita: bool) -> str:
    return "edita" if edita else "lê" if le else "não lê"


def _primeiro(org, pasta, soql) -> str:
    r = consulta(org, soql, pasta)
    if not r:
        raise LookupError(f"nenhum registro para: {soql}")
    return r[0]["Id"]


def resolver(org: str, pasta: Path, ids: dict, alvo: str) -> str:
    tipo, chave = alvo.split(":", 1)
    dono = ids[chave]
    if tipo == "op":
        return _primeiro(org, pasta, f"SELECT Id FROM Opportunity WHERE OwnerId = '{dono}' AND ID_NovaTech__c != null LIMIT 1")
    if tipo == "conta":
        return _primeiro(org, pasta, f"SELECT Id FROM Account WHERE OwnerId = '{dono}' LIMIT 1")
    if tipo == "caso_da_conta":
        return _primeiro(org, pasta, f"SELECT Id FROM Case WHERE Account.OwnerId = '{dono}' AND ID_NovaTech__c != null LIMIT 1")
    if tipo == "caso_de":
        return _primeiro(org, pasta, f"SELECT Id FROM Case WHERE OwnerId = '{dono}' LIMIT 1")
    raise ValueError(alvo)


def medir(org: str, pasta: Path) -> list[tuple[Caso, str]]:
    ids = {r["FederationIdentifier"]: r["Id"] for r in consulta(
        org, "SELECT Id, FederationIdentifier FROM User WHERE FederationIdentifier LIKE 'NT-%' "
             "OR FederationIdentifier LIKE 'REP-%'", pasta)}
    out = []
    for c in CASOS:
        u = ids[c.usuario]
        conjuntos = f"(SELECT PermissionSetId FROM PermissionSetAssignment WHERE AssigneeId = '{u}')"
        if c.alvo.startswith("obj:"):
            obj = c.alvo[4:]
            r = consulta(org, f"SELECT PermissionsRead, PermissionsEdit FROM ObjectPermissions WHERE SobjectType = '{obj}' "
                              f"AND ParentId IN {conjuntos}", pasta)
            real = _nivel(any(x["PermissionsRead"] for x in r), any(x["PermissionsEdit"] for x in r))
        elif c.alvo.startswith("campo:"):
            campo = c.alvo[6:]
            r = consulta(org, f"SELECT PermissionsRead, PermissionsEdit FROM FieldPermissions WHERE Field = '{campo}' "
                              f"AND ParentId IN {conjuntos}", pasta)
            real = _nivel(any(x["PermissionsRead"] for x in r), any(x["PermissionsEdit"] for x in r))
        else:
            registro = resolver(org, pasta, ids, c.alvo)
            r = consulta(org, f"SELECT RecordId, HasReadAccess, HasEditAccess FROM UserRecordAccess "
                              f"WHERE UserId = '{u}' AND RecordId = '{registro}'", pasta)[0]
            real = _nivel(r["HasReadAccess"], r["HasEditAccess"])
        out.append((c, real))
    return out


NOMES = {"REP-000005": "Pietra Rezende (vendas, Norte)", "REP-000009": "José Miguel Pereira (vendas, Norte)",
         "REP-000004": "Lunna Sampaio (vendas, Sul)", "NT-DIR-01": "Marina Albuquerque (CEO)",
         "NT-DIR-02": "Ricardo Teixeira (diretor comercial)", "NT-DIR-03": "Patrícia Moura (diretora de atendimento)",
         "NT-SUP-01": "Fernando Lopes (supervisor)", "NT-SUP-04": "Bruna Costa (atendente)",
         "NT-SUP-06": "Larissa Pinto (atendente)"}


def matriz_md(org: str, pasta: Path) -> str:
    resultado = medir(org, pasta)
    batem = sum(c.esperado == real for c, real in resultado)
    linhas = ["# Matriz de acesso", "",
              f"Perguntado à org em {date.today():%d/%m/%Y} por `python -m atendimento acesso`: "
              "`UserRecordAccess` para registros, `ObjectPermissions` e `FieldPermissions` (dos conjuntos do "
              "usuário, inclusive o do perfil) para objetos e campos.", "",
              f"**{batem} de {len(resultado)} batem com a especificação.**", "",
              "| Pergunta | Usuário | Esperado | Na org | Bate |", "| --- | --- | --- | --- | :---: |"]
    for c, real in resultado:
        linhas.append(f"| {c.pergunta} | {NOMES.get(c.usuario, c.usuario)} | {c.esperado} | {real} | "
                      f"{'sim' if c.esperado == real else '**não**'} |")
    return "\n".join(linhas) + "\n"
