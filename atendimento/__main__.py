"""python -m atendimento usuarios --org ALIAS   cria suporte e diretoria e põe os vendedores no lugar
python -m atendimento casos --org ALIAS      carrega os 2.133 chamados como Casos
python -m atendimento acesso --org ALIAS     gera docs/matriz-de-acesso.md (quem lê e edita o quê); sai com 1 se não bater
python -m atendimento varredura --org ALIAS  gera docs/varredura-de-acesso.md (tudo o que cada pessoa pode)"""
import argparse
from pathlib import Path

from novatech.config import Config
from novatech.generate import generate

from . import casos, usuarios
from .cli import consulta, em_lote, lista_soql, sf

RAIZ = Path(__file__).resolve().parents[1]
MODO_MIGRACAO = "NovaTech_Migracao"  # conjunto do projeto 02


def carregar_casos(org: str, pasta: Path, dados) -> dict:
    df = casos.preparar(dados)
    ids = {r["FederationIdentifier"]: r["Id"] for r in consulta(
        org, "SELECT Id, FederationIdentifier FROM User WHERE FederationIdentifier LIKE 'NT-SUP-%'", pasta)}
    filas = {r["DeveloperName"]: r["Id"] for r in consulta(
        org, "SELECT Id, DeveloperName FROM Group WHERE Type = 'Queue' AND DeveloperName LIKE 'Suporte_%'", pasta)}
    dono = df.pop("_dono")
    df["OwnerId"] = dono.map(lambda d: filas[d[5:]] if d.startswith("FILA:") else ids[d])
    eu = sf("org", "display", "--target-org", org, pasta=pasta)["result"]["username"]
    soql = (f"SELECT Id FROM PermissionSetAssignment WHERE PermissionSet.Name = '{MODO_MIGRACAO}' "
            f"AND Assignee.Username = {lista_soql([eu])}")
    # só tira o modo migração se foi esta carga que o ligou: quem já estava migrando continua
    ja_tinha = bool(consulta(org, soql, pasta))
    if not ja_tinha:
        sf("org", "assign", "permset", "--name", MODO_MIGRACAO, "--target-org", org, pasta=pasta)
    try:
        # histórico não passa por regra do dia a dia nem cria tarefa de pesquisa
        return em_lote(org, "upsert", "Case", df, pasta, "ID_NovaTech__c")
    finally:
        if not ja_tinha:
            for a in consulta(org, soql, pasta):
                sf("data", "delete", "record", "--sobject", "PermissionSetAssignment", "--record-id", a["Id"],
                   "--target-org", org, pasta=pasta)


def main(argv=None):
    p = argparse.ArgumentParser(prog="python -m atendimento", description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("comando", choices=["usuarios", "casos", "acesso", "varredura"])
    p.add_argument("--org", required=True)
    a = p.parse_args(argv)
    pasta = RAIZ / "saida"
    if a.comando == "usuarios":
        ids = usuarios.preparar(a.org, generate(Config())["sales_reps"], pasta)
        print(f"{len(ids)} usuários NovaTech no lugar")
    elif a.comando == "casos":
        print(carregar_casos(a.org, pasta, generate(Config())))
    elif a.comando == "varredura":
        from . import acesso
        (RAIZ / "docs/varredura-de-acesso.md").write_text(acesso.varredura_md(a.org, pasta), encoding="utf-8", newline="\n")
        print("docs/varredura-de-acesso.md gravado")
    else:
        from . import acesso
        texto = acesso.matriz_md(a.org, pasta)
        (RAIZ / "docs/matriz-de-acesso.md").write_text(texto, encoding="utf-8", newline="\n")
        print("docs/matriz-de-acesso.md gravado")
        if "| **não** |" in texto:
            print("a org não bate com a especificação")
            raise SystemExit(1)


if __name__ == "__main__":
    main()
