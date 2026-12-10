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
    alvo: str             # chave do registro, "obj:Objeto", "apaga:Objeto" ou "campo:Objeto.Campo"
    esperado: str         # "edita", "lê", "não lê"; em "apaga:", "apaga" ou "não apaga"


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
    # 10/12/2026: o MRR da conta é o resumo das assinaturas; quem é medido por ele não pode mexer nelas
    Caso("Vendedor não muda o MRR da assinatura", VENDEDOR_NORTE, "campo:Assinatura__c.MRR__c", "lê"),
    Caso("Vendedor não muda o status da assinatura", VENDEDOR_NORTE, "campo:Assinatura__c.Status__c", "lê"),
    Caso("Vendedor não apaga assinatura", VENDEDOR_NORTE, "apaga:Assinatura__c", "não apaga"),
    Caso("Ninguém do suporte apaga caso", "NT-SUP-01", "apaga:Case", "não apaga"),
    # achados pela varredura: quem é medido por um número não pode mexer no que o calcula
    Caso("Vendedor não muda a chave da migração", VENDEDOR_NORTE, "campo:Account.ID_NovaTech__c", "lê"),
    Caso("Vendedor não muda a data de entrada na etapa", VENDEDOR_NORTE, "campo:Opportunity.Entrou_na_Etapa_em__c", "lê"),
    Caso("Vendedor não apaga a marca do alerta de parada", VENDEDOR_NORTE,
         "campo:Opportunity.Alerta_Parada_Enviado_em__c", "lê"),
    Caso("Vendedor não muda as entradas do score", VENDEDOR_NORTE, "campo:Lead.Visitas_ao_Site__c", "lê"),
    Caso("Atendente não muda a abertura do caso (base do SLA)", "NT-SUP-04", "campo:Case.Aberto_em__c", "lê"),
    Caso("Atendente não muda a chave da migração do caso", "NT-SUP-04", "campo:Case.ID_NovaTech__c", "lê"),
    # campos que o projeto 14 criou depois: a diretoria lê todos os campos
    Caso("Diretoria lê os motivos do score do lead", "NT-DIR-02", "campo:Lead.Motivos_do_Score__c", "lê"),
    Caso("Diretoria lê a faixa do score do lead", "NT-DIR-02", "campo:Lead.Faixa_do_Score__c", "lê"),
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
        elif c.alvo.startswith("apaga:"):
            obj = c.alvo[6:]
            r = consulta(org, f"SELECT PermissionsDelete FROM ObjectPermissions WHERE SobjectType = '{obj}' "
                              f"AND ParentId IN {conjuntos}", pasta)
            real = "apaga" if any(x["PermissionsDelete"] for x in r) else "não apaga"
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


# a matriz pergunta o que a especificação espera; a varredura mostra o que ninguém perguntou
PERSONAS = {"NT-SUP-04": "atendente", "NT-SUP-01": "supervisor", "REP-000005": "vendedor",
            "NT-DIR-02": "diretor comercial", "NT-DIR-01": "CEO"}
OBJETOS = ("Account", "Contact", "Lead", "Opportunity", "Case", "Assinatura__c", "Quote", "Product2")


def varrer(org: str, pasta: Path) -> dict[str, dict]:
    """Para cada pessoa: o que ela faz em cada objeto e quais campos customizados ela lê e edita."""
    out = {}
    for fid, papel in PERSONAS.items():
        u = consulta(org, f"SELECT Id FROM User WHERE FederationIdentifier = '{fid}'", pasta)[0]["Id"]
        conjuntos = f"(SELECT PermissionSetId FROM PermissionSetAssignment WHERE AssigneeId = '{u}')"
        nomes = sorted(r["PermissionSet"]["Name"] for r in consulta(
            org, f"SELECT PermissionSet.Name, PermissionSet.IsOwnedByProfile FROM PermissionSetAssignment "
                 f"WHERE AssigneeId = '{u}' AND PermissionSet.IsOwnedByProfile = false", pasta))
        lista = ",".join(f"'{o}'" for o in OBJETOS)
        objetos = {}
        for r in consulta(org, "SELECT SobjectType, PermissionsRead, PermissionsCreate, PermissionsEdit, PermissionsDelete, "
                               "PermissionsViewAllRecords, PermissionsModifyAllRecords FROM ObjectPermissions "
                               f"WHERE SobjectType IN ({lista}) AND ParentId IN {conjuntos}", pasta):
            a = objetos.setdefault(r["SobjectType"], set())
            for k, letra in (("Read", "L"), ("Create", "C"), ("Edit", "E"), ("Delete", "A"),
                             ("ViewAllRecords", "Vt"), ("ModifyAllRecords", "Mt")):
                if r["Permissions" + k]:
                    a.add(letra)
        campos = {}
        for r in consulta(org, "SELECT Field, PermissionsRead, PermissionsEdit FROM FieldPermissions "
                               f"WHERE SobjectType IN ({lista}) AND ParentId IN {conjuntos}", pasta):
            if "__c" in r["Field"] and r["PermissionsRead"]:
                campos[r["Field"]] = "edita" if (r["PermissionsEdit"] or campos.get(r["Field"]) == "edita") else "lê"
        out[fid] = {"papel": papel, "conjuntos": nomes,
                    "objetos": {o: "".join(x for x in ("L", "C", "E", "A", "Vt", "Mt") if x in v)
                                for o, v in sorted(objetos.items()) if v},
                    "campos": dict(sorted(campos.items()))}
    return out


def varredura_md(org: str, pasta: Path) -> str:
    v = varrer(org, pasta)
    linhas = ["# Varredura de acesso", "",
              f"Perguntado à org em {date.today():%d/%m/%Y} por `python -m atendimento varredura`. A matriz responde "
              "as perguntas da especificação; esta lista **tudo** o que cada pessoa pode fazer nos objetos da NovaTech, "
              "para aparecer no diff o que outro projeto abriu sem ninguém perguntar.", "",
              "L lê, C cria, E edita, A apaga, Vt vê todos, Mt modifica todos.", "",
              "| Objeto | " + " | ".join(p["papel"] for p in v.values()) + " |",
              "| --- |" + " :---: |" * len(v)]
    for o in OBJETOS:
        linhas.append(f"| {o} | " + " | ".join(p["objetos"].get(o, "") or "nada" for p in v.values()) + " |")
    todos = sorted({c for p in v.values() for c in p["campos"]})
    linhas += ["", "## Campos customizados", "", "| Campo | " + " | ".join(p["papel"] for p in v.values()) + " |",
               "| --- |" + " :---: |" * len(v)]
    for c in todos:
        linhas.append(f"| `{c}` | " + " | ".join(p["campos"].get(c, "não lê") for p in v.values()) + " |")
    linhas += ["", "## Conjuntos de permissões atribuídos", ""]
    linhas += [f"- {p['papel']}: {', '.join(p['conjuntos']) or 'nenhum'}" for p in v.values()]
    return "\n".join(linhas) + "\n"
