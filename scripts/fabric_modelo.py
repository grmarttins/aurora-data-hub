"""Baixa, envia e cria itens do Fabric (modelo semântico e relatório) pela API REST.

Usa o token do Azure CLI (rode `az login` antes), então não guarda segredo nenhum.

    python scripts/fabric_modelo.py baixar              # modelo -> fabric/sm_aurora.SemanticModel/
    python scripts/fabric_modelo.py enviar              # fabric/sm_aurora.SemanticModel/ -> modelo
    python scripts/fabric_modelo.py criar-relatorio     # cria rel_aurora a partir de fabric/rel_aurora.Report/
    python scripts/fabric_modelo.py baixar-relatorio
    python scripts/fabric_modelo.py enviar-relatorio
    python scripts/fabric_modelo.py enviar-udf          # fabric/udf_aurora.UserDataFunction/ -> udf_aurora (cria se não existir)
    python scripts/fabric_modelo.py baixar-udf

Os arquivos seguem o mesmo formato do Git integration (TMDL e PBIR).
"""
import argparse
import base64
import json
import shutil
import subprocess
import time
import urllib.error
import urllib.request
from pathlib import Path

WORKSPACE_ID = "611163e5-064a-4888-ac97-d4b77230c0e2"
MODELO_ID = "ab7ec9d9-82bd-4922-b4db-554d23e2462f"
RELATORIO_NOME = "rel_aurora"
UDF_NOME = "udf_aurora"

RAIZ = Path(__file__).resolve().parent.parent / "fabric"
PASTA_MODELO = RAIZ / "sm_aurora.SemanticModel"
PASTA_RELATORIO = RAIZ / "rel_aurora.Report"
PASTA_UDF = RAIZ / "udf_aurora.UserDataFunction"
API = "https://api.fabric.microsoft.com/v1"
WS = f"{API}/workspaces/{WORKSPACE_ID}"


def token() -> str:
    return subprocess.run(
        "az account get-access-token --resource https://api.fabric.microsoft.com "
        "--query accessToken -o tsv",
        shell=True, check=True, capture_output=True, text=True,
    ).stdout.strip()


def chamar(metodo: str, url: str, corpo=None):
    dados = json.dumps(corpo).encode() if corpo is not None else None
    req = urllib.request.Request(url, data=dados, method=metodo)
    req.add_header("Authorization", f"Bearer {token()}")
    req.add_header("Content-Type", "application/json")
    try:
        with urllib.request.urlopen(req) as resp:
            texto = resp.read().decode()
            return resp.status, dict(resp.headers), (json.loads(texto) if texto else None)
    except urllib.error.HTTPError as erro:
        raise SystemExit(f"HTTP {erro.code} em {url}\n{erro.read().decode()}")


def aguardar(cabecalhos: dict) -> dict:
    """Operações longas: a API responde 202 e um Location para acompanhar."""
    local = cabecalhos.get("Location")
    while True:
        time.sleep(int(cabecalhos.get("Retry-After", 3)))
        _, _, estado = chamar("GET", local)
        status = (estado or {}).get("status")
        if status == "Succeeded":
            return estado
        if status in ("Failed", "Undefined"):
            raise SystemExit(f"Operação falhou: {json.dumps(estado, indent=2, ensure_ascii=False)}")


def partes_da_pasta(pasta: Path) -> list:
    return [
        {
            "path": arq.relative_to(pasta).as_posix(),
            "payload": base64.b64encode(arq.read_bytes()).decode(),
            "payloadType": "InlineBase64",
        }
        for arq in sorted(pasta.rglob("*"))
        if arq.is_file() and arq.name != ".platform"
    ]


def baixar_item(url_item: str, pasta: Path, formato: str = ""):
    status, cab, corpo = chamar("POST", f"{url_item}/getDefinition{formato}")
    if status == 202:
        aguardar(cab)
        _, _, corpo = chamar("GET", cab["Location"] + "/result")
    if pasta.exists():
        shutil.rmtree(pasta)
    for parte in corpo["definition"]["parts"]:
        destino = pasta / parte["path"]
        destino.parent.mkdir(parents=True, exist_ok=True)
        destino.write_bytes(base64.b64decode(parte["payload"]))
    print(f"baixado: {len(corpo['definition']['parts'])} arquivo(s) em {pasta.name}")


def enviar_item(url_item: str, pasta: Path):
    partes = partes_da_pasta(pasta)
    status, cab, _ = chamar("POST", f"{url_item}/updateDefinition", {"definition": {"parts": partes}})
    if status == 202:
        aguardar(cab)
    print(f"enviado: {len(partes)} arquivo(s) de {pasta.name}")


def id_relatorio() -> str:
    _, _, corpo = chamar("GET", f"{WS}/reports")
    for item in corpo["value"]:
        if item["displayName"] == RELATORIO_NOME:
            return item["id"]
    raise SystemExit(f"Relatório {RELATORIO_NOME} não encontrado no workspace.")


def criar_relatorio():
    corpo = {
        "displayName": RELATORIO_NOME,
        "definition": {"parts": partes_da_pasta(PASTA_RELATORIO)},
    }
    status, cab, resposta = chamar("POST", f"{WS}/reports", corpo)
    if status == 202:
        aguardar(cab)
    print(f"criado: {RELATORIO_NOME} ({id_relatorio()})")


def id_udf(criar: bool = False) -> str:
    _, _, corpo = chamar("GET", f"{WS}/items?type=UserDataFunction")
    for item in corpo["value"]:
        if item["displayName"] == UDF_NOME:
            return item["id"]
    if not criar:
        raise SystemExit(f"Item {UDF_NOME} não encontrado no workspace.")
    status, cab, _ = chamar("POST", f"{WS}/items", {"displayName": UDF_NOME, "type": "UserDataFunction"})
    if status == 202:
        aguardar(cab)
    print(f"criado: {UDF_NOME}")
    return id_udf()


def enviar_udf():
    """Publica as funções. A API pode responder 200 com status Failed no corpo (ex.: erro de validação do Python)."""
    partes = [p for p in partes_da_pasta(PASTA_UDF) if not p["path"].startswith("resources/")]
    status, cab, corpo = chamar("POST", f"{WS}/items/{id_udf(criar=True)}/updateDefinition",
                                {"definition": {"parts": partes}})
    if status == 202:
        corpo = aguardar(cab)
    if (corpo or {}).get("status") == "Failed":
        raise SystemExit(f"Publicação falhou: {json.dumps(corpo.get('error'), indent=2, ensure_ascii=False)}")
    print(f"enviado: {len(partes)} arquivo(s) de {PASTA_UDF.name}")


ACOES = {
    "baixar": lambda: baixar_item(f"{WS}/semanticModels/{MODELO_ID}", PASTA_MODELO, "?format=TMDL"),
    "enviar": lambda: enviar_item(f"{WS}/semanticModels/{MODELO_ID}", PASTA_MODELO),
    "criar-relatorio": criar_relatorio,
    "baixar-relatorio": lambda: baixar_item(f"{WS}/reports/{id_relatorio()}", PASTA_RELATORIO),
    "enviar-relatorio": lambda: enviar_item(f"{WS}/reports/{id_relatorio()}", PASTA_RELATORIO),
    "baixar-udf": lambda: baixar_item(f"{WS}/items/{id_udf()}", PASTA_UDF),
    "enviar-udf": enviar_udf,
}

if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("acao", choices=list(ACOES))
    ACOES[p.parse_args().acao]()
