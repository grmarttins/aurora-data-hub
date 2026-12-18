"""Baixa e envia a definição TMDL do modelo semântico pela API REST do Fabric.

Usa o token do Azure CLI (rode `az login` antes), então não guarda segredo nenhum.

    python scripts/fabric_modelo.py baixar
    python scripts/fabric_modelo.py enviar

Os arquivos ficam em fabric/sm_aurora.SemanticModel/ (mesmo formato do Git integration).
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
PASTA = Path(__file__).resolve().parent.parent / "fabric" / "sm_aurora.SemanticModel"
API = "https://api.fabric.microsoft.com/v1"
BASE = f"{API}/workspaces/{WORKSPACE_ID}/semanticModels/{MODELO_ID}"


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


def aguardar(cabecalhos: dict):
    """Operações longas: a API responde 202 e um Location para acompanhar."""
    local = cabecalhos.get("Location")
    while True:
        time.sleep(int(cabecalhos.get("Retry-After", 3)))
        _, cabecalhos2, estado = chamar("GET", local)
        status = (estado or {}).get("status")
        if status == "Succeeded":
            return cabecalhos2
        if status in ("Failed", "Undefined"):
            raise SystemExit(f"Operação falhou: {json.dumps(estado, indent=2, ensure_ascii=False)}")


def baixar():
    status, cab, corpo = chamar("POST", f"{BASE}/getDefinition?format=TMDL")
    if status == 202:
        aguardar(cab)
        _, _, corpo = chamar("GET", cab["Location"] + "/result")
    if PASTA.exists():
        shutil.rmtree(PASTA)
    for parte in corpo["definition"]["parts"]:
        destino = PASTA / parte["path"]
        destino.parent.mkdir(parents=True, exist_ok=True)
        destino.write_bytes(base64.b64decode(parte["payload"]))
        print("baixado:", parte["path"])


def enviar():
    partes = []
    for arquivo in sorted(PASTA.rglob("*")):
        if arquivo.is_file() and arquivo.name != ".platform":
            partes.append({
                "path": arquivo.relative_to(PASTA).as_posix(),
                "payload": base64.b64encode(arquivo.read_bytes()).decode(),
                "payloadType": "InlineBase64",
            })
    status, cab, _ = chamar("POST", f"{BASE}/updateDefinition", {"definition": {"parts": partes}})
    if status == 202:
        aguardar(cab)
    print(f"enviado: {len(partes)} arquivo(s)")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("acao", choices=["baixar", "enviar"])
    {"baixar": baixar, "enviar": enviar}[p.parse_args().acao]()
