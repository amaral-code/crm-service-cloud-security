"""Os 2.133 chamados do gerador viram Casos, ligados à conta e ao contato principal pelo id externo.

O dono segue a mesma regra de atribuição da org (prioridade antes do tipo): o chamado fechado
fica com o atendente daquela fila; o aberto fica na fila, como um caso novo ficaria.
"""
from pathlib import Path

import pandas as pd
from novatech.config import Config
from novatech.generate import generate

from .usuarios import NOVOS

PRIORIDADE = {"urgente": "Urgente", "alta": "Alta", "média": "Média", "baixa": "Baixa"}
TIPO = {"cobranca": "Cobrança", "usabilidade": "Usabilidade", "desempenho": "Desempenho", "integracao": "Integração",
        "erro": "Erro"}
STATUS = {"resolvido": "Resolvido", "aberto": "Novo"}


def fila(prioridade: str, tipo: str) -> str:
    """A regra Atribuicao_por_Prioridade_e_Tipo, em Python: a carga em lote não roda regra de atribuição."""
    if prioridade == "Urgente":
        return "Suporte_Prioritario"
    if tipo == "Cobrança":
        return "Suporte_Financeiro"
    if tipo in ("Integração", "Erro", "Desempenho"):
        return "Suporte_Tecnico"
    return "Suporte_Geral"


def _utc(s: pd.Series) -> pd.Series:
    # o gerador registra o horário de Brasília; o Salesforce guarda data e hora em UTC
    return (pd.to_datetime(s).dt.tz_localize("America/Sao_Paulo").dt.tz_convert("UTC")
            .dt.strftime("%Y-%m-%dT%H:%M:%SZ").where(s.notna(), None))


def preparar(dados: dict | None = None) -> pd.DataFrame:
    d = dados or generate(Config())
    t = d["tickets"].copy()
    contatos = d["contacts"]
    principal = contatos[contatos["is_primary"]].drop_duplicates("account_id").set_index("account_id")["contact_id"]
    prioridade = t["priority"].map(PRIORIDADE)
    tipo = t["category"].map(TIPO)
    status = t["status"].map(STATUS)
    if prioridade.isna().any() or tipo.isna().any() or status.isna().any():
        raise ValueError("chamado com prioridade, categoria ou status sem correspondência no Salesforce")
    filas = [fila(p, k) for p, k in zip(prioridade, tipo)]
    atendentes = {}
    for p in NOVOS:
        if p.fila:
            atendentes.setdefault(p.fila, []).append(p.id)
    # dentro da fila, um atendente por vez (o técnico tem dois)
    dono = []
    contagem = {}
    for f, aberto in zip(filas, status == "Novo"):
        if aberto:
            dono.append(f"FILA:{f}")
        else:
            i = contagem.get(f, 0)
            contagem[f] = i + 1
            dono.append(atendentes[f][i % len(atendentes[f])])
    nota = t["csat"].astype("Int64")
    return pd.DataFrame({
        "ID_NovaTech__c": t["ticket_id"], "Account.ID_NovaTech__c": t["account_id"],
        "Contact.ID_NovaTech__c": t["account_id"].map(principal),
        "Subject": t["subject"], "Description": t["description"], "Type": tipo, "Priority": prioridade,
        "Status": status, "Aberto_em__c": _utc(t["opened_at"]), "Fechado_em__c": _utc(t["closed_at"]),
        "Nota_de_Satisfacao__c": nota,
        "Pesquisa_Respondida_em__c": pd.to_datetime(t["closed_at"]).dt.strftime("%Y-%m-%d").where(nota.notna(), None),
        "_dono": dono,
    })
