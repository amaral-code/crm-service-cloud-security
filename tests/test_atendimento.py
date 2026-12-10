"""Usuários, carga dos chamados e matriz de acesso, sem org."""
import xml.etree.ElementTree as ET
from pathlib import Path

import pandas as pd
import pytest

from atendimento import acesso, casos, usuarios
from atendimento.cli import lista_soql

NS = {"m": "http://soap.sforce.com/2006/04/metadata"}
REGRA = Path(__file__).resolve().parents[1] / "force-app/main/default/assignmentRules/Case.assignmentRules-meta.xml"


def regra_da_org(prioridade, tipo):
    """Executa a regra de atribuição a partir do XML que vai para a org."""
    for e in ET.parse(REGRA).getroot().find("m:assignmentRule", NS).findall("m:ruleEntry", NS):
        crit = e.find("m:criteriaItems", NS)
        if crit is None:
            return e.find("m:assignedTo", NS).text
        campo, valores = crit.find("m:field", NS).text, crit.find("m:value", NS).text.split(",")
        if (prioridade if campo == "Case.Priority" else tipo) in valores:
            return e.find("m:assignedTo", NS).text


@pytest.mark.parametrize("prioridade", list(casos.PRIORIDADE.values()))
@pytest.mark.parametrize("tipo", list(casos.TIPO.values()))
def test_dono_da_carga_segue_a_regra_da_org(prioridade, tipo):
    # a carga em lote não roda regra de atribuição: a regra em Python não pode divergir da do XML
    assert casos.fila(prioridade, tipo) == regra_da_org(prioridade, tipo)


@pytest.fixture(scope="module")
def lote():
    return casos.preparar()


def test_carga_tem_os_2133_chamados_ligados(lote):
    assert len(lote) == 2133 and lote["ID_NovaTech__c"].is_unique
    assert lote["Account.ID_NovaTech__c"].notna().all() and lote["Contact.ID_NovaTech__c"].notna().all()


def test_chamado_aberto_fica_na_fila_e_fechado_com_atendente(lote):
    abertos = lote[lote["Status"] == "Novo"]
    assert len(abertos) == 4 and abertos["_dono"].str.startswith("FILA:").all()
    fechados = lote[lote["Status"] == "Resolvido"]
    assert fechados["_dono"].str.startswith("NT-SUP-").all()
    assert not fechados["_dono"].eq("NT-SUP-01").any()  # o supervisor não atende fila


def test_nota_e_data_da_pesquisa_andam_juntas(lote):
    tem_nota = lote["Nota_de_Satisfacao__c"].notna()
    assert tem_nota.sum() == 1292
    assert (lote["Pesquisa_Respondida_em__c"].notna() == tem_nota).all()
    assert lote.loc[tem_nota, "Nota_de_Satisfacao__c"].between(1, 5).all()


def test_horario_de_brasilia_vai_em_utc():
    s = pd.Series(["2023-06-13 11:44:00", None])
    out = casos._utc(s)
    assert out[0] == "2023-06-13T14:44:00Z" and pd.isna(out[1])  # vazio vira célula vazia no CSV


def test_usuarios_novos():
    df = usuarios.novos_usuarios("00D000000000001AAA", {p: p for p in ["NovaTech Diretoria", "NovaTech Suporte"]},
                                 {p.papel: p.papel for p in usuarios.NOVOS})
    assert len(df) == 9 and df["Username"].is_unique and df["CommunityNickname"].is_unique
    assert df["Alias"].str.len().max() <= 8
    assert df["Email"].str.endswith(".example").all()  # nenhum e-mail chega a alguém
    assert (df["UserPermissionsSFContentUser"] == "false").all()  # a licença de Content acaba na Developer Edition
    assert df["Username"].str.endswith("@novatech-001aaa.example").all()


def test_todos_os_papeis_dos_vendedores_existem():
    papeis = {p.name.split(".")[0] for p in (REGRA.parents[1] / "roles").glob("*.role-meta.xml")}
    assert set(usuarios.PAPEL_DA_REGIAO.values()) <= papeis
    assert {p.papel for p in usuarios.NOVOS} <= papeis


def test_matriz_cobre_os_tres_times_e_os_tres_niveis():
    assert len(acesso.CASOS) == 34
    assert {c.esperado for c in acesso.CASOS} == {"edita", "lê", "não lê", "não apaga"}
    assert {c.usuario[:6] for c in acesso.CASOS} >= {"REP-00", "NT-DIR", "NT-SUP"}


def test_matriz_marca_o_que_nao_bate(monkeypatch, tmp_path):
    reais = ["não lê"] + [c.esperado for c in acesso.CASOS[1:]]
    monkeypatch.setattr(acesso, "medir", lambda org, pasta: list(zip(acesso.CASOS, reais)))
    texto = acesso.matriz_md("org", tmp_path)
    assert "**33 de 34 batem" in texto and texto.count("| **não** |") == 1


def test_lista_soql_escapa_aspa():
    assert lista_soql(["D'AVILA"]) == r"'D\'AVILA'"


@pytest.mark.parametrize("ja_tinha", [False, True])
def test_carga_so_desliga_o_modo_migracao_que_ela_ligou(monkeypatch, tmp_path, ja_tinha):
    import atendimento.__main__ as m
    chamadas = []
    monkeypatch.setattr(m.casos, "preparar", lambda dados: pd.DataFrame({"_dono": ["FILA:Suporte_Geral"]}))
    monkeypatch.setattr(m, "em_lote", lambda *a, **k: {"processados": 1, "falhas": 0, "motivos": {}})

    def consulta(org, soql, pasta):
        if "PermissionSetAssignment" in soql:
            return [{"Id": "0Pa1"}] if ja_tinha or ("assign" in chamadas) else []
        return [{"DeveloperName": "Suporte_Geral", "Id": "00G1", "FederationIdentifier": "x"}]

    def sf(*args, pasta):
        chamadas.append(args[1])
        return {"result": {"username": "admin@org.example"}}

    monkeypatch.setattr(m, "consulta", consulta)
    monkeypatch.setattr(m, "sf", sf)
    m.carregar_casos("org", tmp_path, None)
    # quem já estava em modo migração continua nele; quem não estava sai como entrou
    assert chamadas == (["display"] if ja_tinha else ["display", "assign", "delete"])


@pytest.mark.parametrize("org_tem_o_14", [True, False])
def test_diretoria_recebe_a_leitura_do_score_so_se_existir(org_tem_o_14):
    existentes = {p.id: "U-" + p.id for p in usuarios.NOVOS} | {"REP-000001": "U-REP"}
    conjuntos = {c: "PS-" + c for c in ("NovaTech_Atendimento_Leitura", "NovaTech_Diretoria", "NovaTech_Suporte")}
    if org_tem_o_14:
        conjuntos["NovaTech_Score_Leitura"] = "PS-SCORE"
    querem = usuarios.atribuicoes(existentes, ["REP-000001"], conjuntos)
    com_score = {u for u, c in querem if c == "PS-SCORE"}
    diretoria = {"U-" + p.id for p in usuarios.NOVOS if p.conjunto == "NovaTech_Diretoria"}
    assert com_score == (diretoria if org_tem_o_14 else set())
