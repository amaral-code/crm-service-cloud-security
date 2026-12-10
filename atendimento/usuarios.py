"""Os três times na org: cria suporte e diretoria, e coloca os 15 vendedores no perfil e no papel da região.

Usuário não se apaga no Salesforce, só se desativa: por isso cada um tem um id fixo
(FederationIdentifier) e rodar de novo só cria quem falta.
"""
from dataclasses import dataclass
from pathlib import Path

import pandas as pd

from .cli import consulta, em_lote, lista_soql, sf


@dataclass(frozen=True)
class Pessoa:
    id: str
    nome: str
    sobrenome: str
    cargo: str
    papel: str
    perfil: str
    conjunto: str
    fila: str | None = None  # fila em que o atendente atende (os casos migrados ficam com ele)


NOVOS = [
    Pessoa("NT-DIR-01", "Marina", "Albuquerque", "CEO", "CEO", "NovaTech Diretoria", "NovaTech_Diretoria"),
    Pessoa("NT-DIR-02", "Ricardo", "Teixeira", "Diretor comercial", "Diretor_Comercial", "NovaTech Diretoria",
           "NovaTech_Diretoria"),
    Pessoa("NT-DIR-03", "Patrícia", "Moura", "Diretora de atendimento", "Diretor_de_Atendimento", "NovaTech Diretoria",
           "NovaTech_Diretoria"),
    Pessoa("NT-SUP-01", "Fernando", "Lopes", "Supervisor de suporte", "Supervisor_de_Suporte", "NovaTech Suporte",
           "NovaTech_Suporte"),
    Pessoa("NT-SUP-02", "Camila", "Rocha", "Atendente", "Atendente_de_Suporte", "NovaTech Suporte", "NovaTech_Suporte",
           "Suporte_Prioritario"),
    Pessoa("NT-SUP-03", "Diego", "Martins", "Atendente", "Atendente_de_Suporte", "NovaTech Suporte", "NovaTech_Suporte",
           "Suporte_Financeiro"),
    Pessoa("NT-SUP-04", "Bruna", "Costa", "Atendente", "Atendente_de_Suporte", "NovaTech Suporte", "NovaTech_Suporte",
           "Suporte_Tecnico"),
    Pessoa("NT-SUP-05", "Rafael", "Nogueira", "Atendente", "Atendente_de_Suporte", "NovaTech Suporte", "NovaTech_Suporte",
           "Suporte_Tecnico"),
    Pessoa("NT-SUP-06", "Larissa", "Pinto", "Atendente", "Atendente_de_Suporte", "NovaTech Suporte", "NovaTech_Suporte",
           "Suporte_Geral"),
]
PAPEL_DA_REGIAO = {"Norte": "Vendedores_Norte", "Nordeste": "Vendedores_Nordeste",
                   "Centro-Oeste": "Vendedores_Centro_Oeste", "Sul": "Vendedores_Sul"}


# conjuntos só de leitura de outros projetos que a diretoria recebe quando existem na org
LEITURA_DA_DIRETORIA = ("NovaTech_Score_Leitura",)   # projeto 14: score, faixa, motivos e data


def _sem_acento(t: str) -> str:
    import unicodedata
    return "".join(c for c in unicodedata.normalize("NFD", t) if unicodedata.category(c) != "Mn").lower()


def novos_usuarios(org_id: str, perfis: dict, papeis: dict) -> pd.DataFrame:
    linhas = []
    for p in NOVOS:
        local = f"{_sem_acento(p.nome)}.{_sem_acento(p.sobrenome)}.{p.id[-6:].lower().replace('-', '')}"
        linhas.append({
            "FederationIdentifier": p.id, "FirstName": p.nome, "LastName": p.sobrenome, "Title": p.cargo,
            "Email": f"{local}@novatech.example",
            # nome de usuário é único no Salesforce inteiro: o id da org evita colidir
            "Username": f"{local}@novatech-{org_id[-6:].lower()}.example",
            "Alias": (_sem_acento(p.nome)[:4] + _sem_acento(p.sobrenome)[:4])[:8], "CommunityNickname": local,
            "ProfileId": perfis[p.perfil], "UserRoleId": papeis[p.papel],
            "Department": "Diretoria" if p.perfil.endswith("Diretoria") else "Suporte",
            "TimeZoneSidKey": "America/Sao_Paulo", "LocaleSidKey": "pt_BR", "LanguageLocaleKey": "pt_BR",
            "EmailEncodingKey": "UTF-8", "UserPermissionsSFContentUser": "false",
        })
    return pd.DataFrame(linhas)


def atribuicoes(existentes: dict, rep_ids, conjuntos: dict) -> list[tuple[str, str]]:
    """(usuário, conjunto) que cada um precisa: vendas ganha a leitura do atendimento; cada novo, o do seu time.

    A diretoria lê todos os campos, inclusive os que outros projetos criam depois. O campo é do
    projeto que o criou, e o conjunto de leitura também: aqui só se atribui o que existir na org."""
    querem = [(existentes[r], conjuntos["NovaTech_Atendimento_Leitura"]) for r in rep_ids]
    querem += [(existentes[p.id], conjuntos[p.conjunto]) for p in NOVOS]
    querem += [(existentes[p.id], conjuntos[c]) for p in NOVOS if p.conjunto == "NovaTech_Diretoria"
               for c in LEITURA_DA_DIRETORIA if c in conjuntos]
    return querem


def preparar(org: str, vendedores: pd.DataFrame, pasta: Path) -> dict[str, str]:
    """Garante os 24 usuários no lugar certo. Devolve FederationIdentifier -> Id."""
    perfis = {r["Name"]: r["Id"] for r in consulta(org, "SELECT Id, Name FROM Profile WHERE Name LIKE 'NovaTech %'", pasta)}
    papeis = {r["DeveloperName"]: r["Id"] for r in consulta(org, "SELECT Id, DeveloperName FROM UserRole", pasta)}
    ids = lambda: {r["FederationIdentifier"]: r["Id"] for r in consulta(
        org, "SELECT Id, FederationIdentifier FROM User WHERE FederationIdentifier LIKE 'NT-%' "
             "OR FederationIdentifier LIKE 'REP-%'", pasta)}
    existentes = ids()
    org_id = sf("org", "display", "--target-org", org, pasta=pasta)["result"]["id"]
    novos = novos_usuarios(org_id, perfis, papeis)
    faltam = novos[~novos["FederationIdentifier"].isin(existentes)]
    if len(faltam):
        r = em_lote(org, "insert", "User", faltam, pasta)
        if r["falhas"]:
            raise RuntimeError(f"usuários: {r['motivos']}")
    existentes = ids()

    # vendedores: perfil de vendas e o papel da região; atendentes respondem ao supervisor
    atualizar = pd.DataFrame({
        "Id": vendedores["rep_id"].map(existentes),
        "ProfileId": perfis["NovaTech Vendas"],
        "UserRoleId": vendedores["region"].map(PAPEL_DA_REGIAO).map(papeis),
    })
    supervisor = existentes["NT-SUP-01"]
    atendentes = pd.DataFrame({"Id": [existentes[p.id] for p in NOVOS if p.papel == "Atendente_de_Suporte"],
                               "ManagerId": supervisor})
    for df in (atualizar, atendentes):
        r = em_lote(org, "update", "User", df, pasta)
        if r["falhas"]:
            raise RuntimeError(f"atualizar usuários: {r['motivos']}")

    # conjuntos de permissões: vendas ganha a leitura do atendimento; cada novo, o do seu time
    conjuntos = {r["Name"]: r["Id"] for r in consulta(org, "SELECT Id, Name FROM PermissionSet WHERE Name LIKE 'NovaTech%'", pasta)}
    querem = atribuicoes(existentes, vendedores["rep_id"], conjuntos)
    tem = {(r["AssigneeId"], r["PermissionSetId"]) for r in consulta(
        org, f"SELECT AssigneeId, PermissionSetId FROM PermissionSetAssignment WHERE PermissionSetId IN "
             f"({lista_soql(set(conjuntos.values()))})", pasta)}
    faltam = [q for q in querem if q not in tem]
    if faltam:
        r = em_lote(org, "insert", "PermissionSetAssignment",
                    pd.DataFrame(faltam, columns=["AssigneeId", "PermissionSetId"]), pasta)
        if r["falhas"]:
            raise RuntimeError(f"conjuntos: {r['motivos']}")
    return existentes
