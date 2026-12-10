"""Simula o envio das bases dos setores por e-mail (Outlook + Microsoft Graph).

Versão atual: envia apenas um e-mail de teste, sem anexo.

Uso:  python scripts/enviar_emails.py --setor vendas
.env: CLIENT_ID e EMAIL_GERENTE
"""
import argparse
import os
import sys
from pathlib import Path

import msal
import requests
from dotenv import load_dotenv

RAIZ = Path(__file__).resolve().parent.parent
SETORES = ["vendas", "financeiro", "rh", "logistica", "marketing"]
AUTORIDADE = "https://login.microsoftonline.com/consumers"  # contas pessoais
ESCOPOS = ["Mail.Send"]
URL_ENVIO = "https://graph.microsoft.com/v1.0/me/sendMail"


def obter_token(client_id: str, setor: str) -> str:
    """Faz login na conta do setor. O navegador só abre se não houver token salvo."""
    arquivo = RAIZ / f"token_{setor}.json"  # ignorado pelo Git (token*.json)
    cache = msal.SerializableTokenCache()
    if arquivo.exists():
        cache.deserialize(arquivo.read_text(encoding="utf-8"))

    app = msal.PublicClientApplication(client_id, authority=AUTORIDADE, token_cache=cache)
    contas = app.get_accounts()
    resultado = app.acquire_token_silent(ESCOPOS, account=contas[0]) if contas else None
    if not resultado:
        print(f"Abrindo o navegador: entre com a conta do setor '{setor}'.")
        resultado = app.acquire_token_interactive(ESCOPOS, prompt="select_account")

    if "access_token" not in resultado:
        sys.exit(f"Falha no login: {resultado.get('error')}: {resultado.get('error_description')}")

    if cache.has_state_changed:
        arquivo.write_text(cache.serialize(), encoding="utf-8")

    print(f"Remetente: {app.get_accounts()[0]['username']}")
    return resultado["access_token"]


def enviar(token: str, destino: str, assunto: str, corpo: str) -> None:
    mensagem = {
        "subject": assunto,
        "body": {"contentType": "Text", "content": corpo},
        "toRecipients": [{"emailAddress": {"address": destino}}],
    }
    resposta = requests.post(
        URL_ENVIO,
        headers={"Authorization": f"Bearer {token}"},
        json={"message": mensagem},
        timeout=30,
    )
    if resposta.status_code != 202:  # 202 = aceito para envio
        sys.exit(f"Falha no envio ({resposta.status_code}): {resposta.text}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--setor", choices=SETORES, default="vendas")
    setor = parser.parse_args().setor

    load_dotenv(RAIZ / ".env", encoding="utf-8-sig")
    client_id = os.getenv("CLIENT_ID")
    destino = os.getenv("EMAIL_GERENTE")
    if not client_id or not destino:
        sys.exit("Preencha CLIENT_ID e EMAIL_GERENTE no arquivo .env")

    token = obter_token(client_id, setor)
    enviar(token, destino, f"[Aurora][{setor.capitalize()}] Teste de envio",
           "E-mail de teste do Aurora Data Hub.")
    print(f"E-mail enviado para {destino}")


if __name__ == "__main__":
    main()
