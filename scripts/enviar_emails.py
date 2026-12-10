"""Simula os setores enviando as bases por e-mail ao gerente (Gmail API).

Por padrão apenas SIMULA. Para enviar de verdade, use --enviar.

Uso:
  python scripts/enviar_emails.py --setor vendas --mes 2026-01            # simula
  python scripts/enviar_emails.py --setor vendas --mes 2026-01 --enviar   # envia
  python scripts/enviar_emails.py --mes 2026-01 --enviar                  # 5 setores

Requer:
  client_secret.json  credencial OAuth (app para computador) do Google Cloud
  .env                GMAIL_REMETENTE e EMAIL_GERENTE
Na primeira execução o navegador abre para autorizar; o login fica em token_gmail.json.
"""
import argparse
import base64
import os
import sys
import time
from email.message import EmailMessage
from email.utils import formataddr
from pathlib import Path

from dotenv import load_dotenv
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

RAIZ = Path(__file__).resolve().parent.parent
RAW = RAIZ / "data" / "raw"
CLIENT_SECRET = RAIZ / "client_secret.json"  # ignorado pelo Git
TOKEN = RAIZ / "token_gmail.json"            # ignorado pelo Git
ESCOPOS = ["https://www.googleapis.com/auth/gmail.send"]  # só enviar; não lê a caixa
SETORES = {
    "vendas": ("Carlos Mendes", "Vendas"),
    "financeiro": ("Ana Lima", "Financeiro"),
    "rh": ("Juliana Rocha", "RH"),
    "logistica": ("Pedro Santos", "Logística"),
    "marketing": ("Marina Costa", "Marketing"),
}
INTERVALO_SEGUNDOS = 20  # evita rajada de envios


def autenticar():
    """Usa o token salvo; se não houver ou estiver vencido, abre o navegador."""
    cred = Credentials.from_authorized_user_file(TOKEN, ESCOPOS) if TOKEN.exists() else None
    if cred and cred.expired and cred.refresh_token:
        try:
            cred.refresh(Request())
        except Exception:
            cred = None  # token revogado ou expirado: faz login de novo
    if not cred or not cred.valid:
        if not CLIENT_SECRET.exists():
            sys.exit("client_secret.json não encontrado na raiz do projeto. Veja o README.")
        flow = InstalledAppFlow.from_client_secrets_file(CLIENT_SECRET, ESCOPOS)
        print("Abrindo o navegador: entre com a conta Gmail remetente.")
        cred = flow.run_local_server(port=0)
    TOKEN.write_text(cred.to_json(), encoding="utf-8")
    return build("gmail", "v1", credentials=cred, cache_discovery=False)


def montar(setor: str, arquivo: Path, mes: str, remetente: str, destino: str) -> dict:
    nome, area = SETORES[setor]
    msg = EmailMessage()
    msg["From"] = formataddr((f"{nome} - {area}", remetente))
    msg["To"] = destino
    msg["Subject"] = f"[Aurora][{area}] Relatório {mes}"
    msg.set_content(
        f"Olá!\n\nSegue em anexo o relatório de {area} referente a {mes}.\n\nAbraço,\n{nome}"
    )
    msg.add_attachment(
        arquivo.read_bytes(),
        maintype="application",
        subtype="vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        filename=arquivo.name,
    )
    return {"raw": base64.urlsafe_b64encode(msg.as_bytes()).decode()}


def main():
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("--setor", choices=list(SETORES), help="padrão: todos")
    parser.add_argument("--mes", required=True, help="formato AAAA-MM, ex.: 2026-01")
    parser.add_argument("--enviar", action="store_true", help="envia de verdade")
    args = parser.parse_args()

    setores = [args.setor] if args.setor else list(SETORES)
    arquivos = [(s, RAW / s / f"{s}_{args.mes}.xlsx") for s in setores]
    faltando = [a.name for _, a in arquivos if not a.exists()]
    if faltando:
        sys.exit(f"Arquivo(s) não encontrado(s): {', '.join(faltando)}")

    if not args.enviar:
        print("SIMULAÇÃO (nada foi enviado):")
        for _, arquivo in arquivos:
            print(f"  {arquivo.name}")
        print("Use --enviar para mandar de verdade.")
        return

    load_dotenv(RAIZ / ".env", encoding="utf-8-sig")
    remetente = os.getenv("GMAIL_REMETENTE")
    destino = os.getenv("EMAIL_GERENTE")
    if not remetente or not destino:
        sys.exit("Preencha GMAIL_REMETENTE e EMAIL_GERENTE no arquivo .env")

    gmail = autenticar()
    for i, (setor, arquivo) in enumerate(arquivos):
        if i:
            time.sleep(INTERVALO_SEGUNDOS)
        try:
            gmail.users().messages().send(
                userId="me", body=montar(setor, arquivo, args.mes, remetente, destino)
            ).execute()
        except HttpError as erro:
            sys.exit(f"Falha ao enviar {arquivo.name}: {erro}")
        print(f"Enviado: {arquivo.name} -> {destino}")


if __name__ == "__main__":
    main()
