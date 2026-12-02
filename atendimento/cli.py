"""Chamadas à Salesforce CLI. A consulta vai por arquivo: aspas na linha de comando passam por cmd.exe."""
import json
import shutil
import subprocess
from pathlib import Path

import pandas as pd

SF = shutil.which("sf") or "sf"


class ErroNaOrg(RuntimeError):
    pass


def sf(*args, pasta: Path) -> dict:
    r = subprocess.run([SF, *args, "--json"], capture_output=True, text=True, encoding="utf-8", cwd=pasta)
    try:
        saida = json.loads(r.stdout)
    except json.JSONDecodeError:
        raise ErroNaOrg(f"sf {' '.join(args[:2])}: {r.stderr.strip() or r.stdout.strip()}") from None
    if saida.get("status", 1) != 0 and saida.get("name") != "FailedRecordDetailsError":
        raise ErroNaOrg(f"sf {' '.join(args[:2])}: {saida.get('message')}")
    return saida


def consulta(org: str, soql: str, pasta: Path) -> list[dict]:
    pasta.mkdir(parents=True, exist_ok=True)
    arq = pasta / "_consulta.soql"
    arq.write_text(soql, encoding="utf-8")
    return sf("data", "query", "--file", str(arq), "--target-org", org, pasta=pasta)["result"]["records"]


def lista_soql(valores) -> str:
    """Valores entre aspas para um IN do SOQL, com aspa e barra escapadas."""
    return ",".join("'" + str(v).replace("\\", r"\\").replace("'", r"\'") + "'" for v in valores)


def em_lote(org: str, operacao: str, objeto: str, df: pd.DataFrame, pasta: Path, chave: str | None = None) -> dict:
    """insert, update ou upsert pela Bulk API 2.0. Devolve processados, falhas e o motivo de cada falha."""
    pasta.mkdir(parents=True, exist_ok=True)
    arq = pasta / f"{objeto}_{operacao}.csv"
    df.to_csv(arq, index=False, encoding="utf-8", lineterminator="\n")
    comando = {"insert": ["data", "import", "bulk"], "update": ["data", "update", "bulk"],
               "upsert": ["data", "upsert", "bulk"]}[operacao]
    extra = ["--external-id", chave] if operacao == "upsert" else []
    saida = sf(*comando, "--sobject", objeto, "--file", str(arq), *extra, "--target-org", org, "--wait", "30",
               "--line-ending", "LF", pasta=pasta)
    r = saida.get("result") or {}
    job = r.get("jobInfo", {}).get("id") or r.get("jobId") or (saida.get("data") or {}).get("jobId")
    res = sf("data", "bulk", "results", "--job-id", job, "--target-org", org, pasta=pasta)["result"]
    motivos = {}
    if res["failedRecords"]:
        motivos = pd.read_csv(pasta / res["failedFilePath"])["sf__Error"].value_counts().to_dict()
    return {"processados": int(res["processedRecords"]), "falhas": int(res["failedRecords"]), "motivos": motivos}
