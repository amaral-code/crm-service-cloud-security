"""Metadados conferidos sem org: o que o manifesto promete existe, e a segurança segue a especificação."""
import re
import xml.etree.ElementTree as ET
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parents[1]
FONTE = RAIZ / "force-app/main/default"
NS = {"m": "http://soap.sforce.com/2006/04/metadata"}
T = lambda tag: f"{{{NS['m']}}}{tag}"

CAMINHO = {
    "AssignmentRule": lambda n: f"assignmentRules/{n.split('.')[0]}.assignmentRules-meta.xml",
    "EscalationRule": lambda n: f"escalationRules/{n.split('.')[0]}.escalationRules-meta.xml",
    "SharingOwnerRule": lambda n: f"sharingRules/{n.split('.')[0]}.sharingRules-meta.xml",
    "CustomField": lambda n: "objects/{}/fields/{}.field-meta.xml".format(*n.split(".")),
    "CustomObject": lambda n: f"objects/{n}/{n}.object-meta.xml",
    "ValidationRule": lambda n: "objects/{}/validationRules/{}.validationRule-meta.xml".format(*n.split(".")),
    "StandardValueSet": lambda n: f"standardValueSets/{n}.standardValueSet-meta.xml",
    "Queue": lambda n: f"queues/{n}.queue-meta.xml",
    "Flow": lambda n: f"flows/{n}.flow-meta.xml",
    "QuickAction": lambda n: f"quickActions/{n}.quickAction-meta.xml",
    "Layout": lambda n: f"layouts/{n}.layout-meta.xml",
    "PermissionSet": lambda n: f"permissionsets/{n}.permissionset-meta.xml",
    "Profile": lambda n: f"profiles/{n}.profile-meta.xml",
    "Role": lambda n: f"roles/{n}.role-meta.xml",
    "Report": lambda n: f"reports/{n.rstrip('/')}.reportFolder-meta.xml" if n.endswith("/") else f"reports/{n}.report-meta.xml",
    "Dashboard": lambda n: (f"dashboards/{n.rstrip('/')}.dashboardFolder-meta.xml" if n.endswith("/")
                            else f"dashboards/{n}.dashboard-meta.xml"),
}


def ler(rel):
    return ET.parse(FONTE / rel).getroot()


def manifesto():
    raiz = ET.parse(RAIZ / "manifest/package.xml").getroot()
    return [(t.find("m:name", NS).text, m.text) for t in raiz.findall("m:types", NS) for m in t.findall("m:members", NS)]


def test_manifesto_e_arquivos_batem_nos_dois_sentidos():
    prometidos = {CAMINHO[t](n) for t, n in manifesto()}
    arquivos = {p.relative_to(FONTE).as_posix() for p in FONTE.rglob("*-meta.xml")}
    assert prometidos - arquivos == set(), "no manifesto sem arquivo"
    assert arquivos - prometidos == set(), "arquivo que o retrieve não traria de volta"


def test_regras_so_pelo_nome_no_manifesto():
    # o contêiner (AssignmentRules: Case) traz todas as regras do objeto, inclusive as de exemplo da org,
    # que apontam para o usuário administrador pelo e-mail
    tipos = {t for t, _ in manifesto()}
    assert not tipos & {"AssignmentRules", "EscalationRules", "SharingRules"}


def test_xml_valido():
    for p in FONTE.rglob("*-meta.xml"):
        ET.parse(p)


@pytest.mark.parametrize("obj", ["Account", "Opportunity", "Lead", "Case"])
def test_owd_privado(obj):
    assert ler(f"objects/{obj}/{obj}.object-meta.xml").find("m:sharingModel", NS).text == "Private"


def test_hierarquia_fecha_no_ceo():
    papeis = {p.name.split(".")[0]: ET.parse(p).getroot() for p in FONTE.glob("roles/*.role-meta.xml")}
    assert len(papeis) == 10
    for nome, r in papeis.items():
        pai = r.find("m:parentRole", NS)
        caminho, atual = [nome], pai.text if pai is not None else None
        while atual:
            assert atual in papeis, f"{nome}: pai {atual} não existe"
            caminho.append(atual)
            p = papeis[atual].find("m:parentRole", NS)
            atual = p.text if p is not None else None
        assert caminho[-1] == "CEO"


def test_suporte_nao_ve_oportunidade_das_contas_pelo_papel():
    for papel in ["Diretor_de_Atendimento", "Supervisor_de_Suporte", "Atendente_de_Suporte"]:
        assert ler(f"roles/{papel}.role-meta.xml").find("m:opportunityAccessLevel", NS).text == "None"


def perfil(time_):
    return ler(f"profiles/NovaTech {time_}.profile-meta.xml")


def objetos(time_):
    return {o.find("m:object", NS).text: {c.tag.split("}")[1]: c.text for c in o}
            for o in perfil(time_).findall("m:objectPermissions", NS)}


BASE = {"ActivitiesAccess", "AllowUniversalSearch", "ChatterInternalUser", "ChatterOwnGroups", "CreateCustomizeFilters",
        "CreateCustomizeReports", "EditEvent", "EditTask", "EmailSingle", "EnableNotifications", "LightningExperienceUser",
        "RunReports", "SelectFilesFromSalesforce", "ShowCompanyNameAsUserBadge", "SubscribeToLightningReports",
        "UseWebLink", "ViewHelpLink",
        # o Salesforce liga estas duas sozinho em todo perfil da licença Salesforce: ler artigo de
        # Knowledge e abrir app de console. Inofensivas, mas ficam listadas para nada entrar escondido
        "AllowViewKnowledge", "LightningConsoleAllowedForUser"}
EXTRA = {"Vendas": {"ConvertLeads"}, "Suporte": set(), "Diretoria": {"ExportReport"}}


@pytest.mark.parametrize("time_", ["Vendas", "Suporte", "Diretoria"])
def test_perfil_com_o_minimo_da_funcao(time_):
    ligadas = {u.find("m:name", NS).text for u in perfil(time_).findall("m:userPermissions", NS)
               if u.find("m:enabled", NS).text == "true"}
    assert ligadas == BASE | EXTRA[time_]  # 19 ou 20; o Usuário Padrão tem 50
    assert not ligadas & {"ApiEnabled", "ViewSetup", "ViewSetupAuditTrail", "ModifyAllData", "ViewAllData"}


def test_suporte_nao_abre_lead_nem_oportunidade():
    obj = objetos("Suporte")
    for o in ("Lead", "Opportunity"):
        assert o not in obj or obj[o]["allowRead"] == "false"
    assert obj["Case"]["allowEdit"] == "true" and obj["Account"]["allowEdit"] == "false"


def test_diretoria_ve_tudo_e_nao_edita_nada():
    for o, p in objetos("Diretoria").items():
        assert p["allowEdit"] == "false" and p["allowCreate"] == "false" and p["allowDelete"] == "false", o
        if o != "Product2":
            assert p["viewAllRecords"] == "true", o


def test_ninguem_apaga_registro():
    for time_ in ("Vendas", "Suporte", "Diretoria"):
        assert all(p["allowDelete"] == "false" and p["modifyAllRecords"] == "false" for p in objetos(time_).values())


def campos(conjunto):
    return {f.find("m:field", NS).text: f.find("m:editable", NS).text
            for f in ler(f"permissionsets/{conjunto}.permissionset-meta.xml").findall("m:fieldPermissions", NS)}


def test_suporte_atende_sem_ver_quanto_o_cliente_paga():
    c = campos("NovaTech_Suporte")
    assert "Account.MRR_Ativo__c" not in c and "Assinatura__c.MRR__c" not in c
    assert c["Case.Nota_de_Satisfacao__c"] == "true"


@pytest.mark.parametrize("conjunto", ["NovaTech_Atendimento_Leitura", "NovaTech_Diretoria"])
def test_conjunto_so_de_leitura(conjunto):
    assert set(campos(conjunto).values()) == {"false"}


def test_regra_de_contas_nao_abre_oportunidade():
    r = ler("sharingRules/Account.sharingRules-meta.xml").find("m:sharingOwnerRules", NS)
    assert r.find("m:accessLevel", NS).text == "Read"
    assert r.find("m:accountSettings/m:opportunityAccessLevel", NS).text == "None"


SLA = {"Urgente": 8, "Alta": 16, "Média": 24, "Baixa": 48}


def test_escalonamento_usa_o_mesmo_prazo_da_formula():
    formula = ler("objects/Case/fields/Prazo_do_SLA__c.field-meta.xml").find("m:formula", NS).text
    horas = dict(re.findall(r'"([^"]+)", (\d+)', formula))
    entradas = ler("escalationRules/Case.escalationRules-meta.xml").find("m:escalationRule", NS).findall("m:ruleEntry", NS)
    minutos = {e.find("m:criteriaItems/m:value", NS).text: int(e.find("m:escalationAction/m:minutesToEscalation", NS).text)
               for e in entradas}
    assert {p: int(h) for p, h in horas.items()} == {p: h for p, h in SLA.items() if p != "Baixa"}
    assert "48" in formula.split(",")[-1]  # o "senão" da fórmula é a Baixa
    assert minutos == {p: h * 60 for p, h in SLA.items()}


def test_atribuicao_olha_a_prioridade_antes_do_tipo():
    entradas = ler("assignmentRules/Case.assignmentRules-meta.xml").find("m:assignmentRule", NS).findall("m:ruleEntry", NS)
    primeira = entradas[0].find("m:criteriaItems", NS)
    assert (primeira.find("m:field", NS).text, primeira.find("m:value", NS).text) == ("Case.Priority", "Urgente")
    assert entradas[0].find("m:assignedTo", NS).text == "Suporte_Prioritario"


def test_origem_sem_valor_padrao():
    # o gerador não registra o canal: um padrão marcaria os 2.133 casos migrados como e-mail
    valores = ler("standardValueSets/CaseOrigin.standardValueSet-meta.xml").findall("m:standardValue", NS)
    assert all(v.find("m:default", NS).text == "false" for v in valores)


@pytest.mark.parametrize("nome", ["Pedir_Pesquisa_de_Satisfacao", "Alerta_de_Nota_Baixa"])
def test_flow_automatico_respeita_o_modo_migracao(nome):
    r = ler(f"flows/{nome}.flow-meta.xml")
    assert r.find("m:status", NS).text == "Active"
    assert "NOT({!$Permission.Modo_Migracao})" in r.find("m:start/m:filterFormula", NS).text


def test_pedido_de_pesquisa_so_para_dono_pessoa():
    # tarefa não pode ser de fila: sem a condição, o Flow falharia em todo caso resolvido na fila
    formula = ler("flows/Pedir_Pesquisa_de_Satisfacao.flow-meta.xml").find("m:start/m:filterFormula", NS).text
    assert 'LEFT({!$Record.OwnerId}, 3) = "005"' in formula


def test_pastas_do_suporte_nao_abertas_para_vendas():
    for arq in ["reports/NovaTech_Suporte.reportFolder-meta.xml", "dashboards/NovaTech_Suporte.dashboardFolder-meta.xml"]:
        para = {s.find("m:sharedTo", NS).text for s in ler(arq).findall("m:folderShares", NS)}
        assert para == {"Diretor_de_Atendimento", "CEO"}


def test_nenhum_email_ou_usuario_fixo():
    for p in FONTE.rglob("*-meta.xml"):
        texto = p.read_text(encoding="utf-8")
        assert not re.search(r"[\w.+-]+@[\w-]+\.(com|br|org|net)\b", texto), p.name
        assert "<runningUser>" not in texto


@pytest.mark.parametrize("campo", ["Case.Aberto_em__c", "Case.Fechado_em__c", "Case.ID_NovaTech__c"])
def test_atendente_nao_mexe_no_que_mede_o_sla(campo):
    # abertura e fechamento são a base do SLA: voltar a abertura transformava estourado em cumprido.
    # A chave é da migração. Achado pela varredura de acesso em 10/12/2026
    campos = {f.find("m:field", NS).text: f for f in ler("permissionsets/NovaTech_Suporte.permissionset-meta.xml")
              .findall("m:fieldPermissions", NS)}
    assert (campos[campo].find("m:readable", NS).text, campos[campo].find("m:editable", NS).text) == ("true", "false")
