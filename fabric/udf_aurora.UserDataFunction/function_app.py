# udf_aurora · User Data Functions do painel Aurora Data Hub
#
# fn_confirmar_recebimento: chamada pelo botão "Confirmar e enviar mensagem" da página Recebimentos.
#   1. busca o recebimento em gold.fato_recebimentos (wh_aurora);
#   2. monta o rascunho da mensagem (o mesmo texto da medida [Rascunho mensagem] do modelo);
#   3. grava o pedido em lh_aurora Files/entrada-email/_saida/ -> o Logic App la-aurora-envio envia ao setor;
#   4. registra a confirmação em gold.confirmacoes (quem, quando, texto).
#
# Conexões (definition.json -> connectedDataSources): whaurora = wh_aurora, lhaurora = lh_aurora.

import fabric.functions as fn
import datetime
import json
import uuid

udf = fn.UserDataFunctions()

MESES = ["janeiro", "fevereiro", "março", "abril", "maio", "junho",
         "julho", "agosto", "setembro", "outubro", "novembro", "dezembro"]


def rascunho(nome_setor: str, anexos: str, competencia: str) -> str:
    """Mensagem padrão para o setor. Manter igual à medida DAX [Rascunho mensagem]."""
    anexos = (anexos or "").strip()
    if not anexos:
        recebemos = "Recebemos o seu e-mail"
    elif "," in anexos:
        recebemos = f"Recebemos os arquivos {anexos}"
    else:
        recebemos = f"Recebemos o arquivo {anexos}"
    periodo = ""
    if competencia and len(competencia) == 7:
        periodo = f" de {MESES[int(competencia[5:7]) - 1]}/{competencia[:4]}"
    return (f"Olá, equipe de {nome_setor}!\n\n"
            f"{recebemos} e os dados{periodo} já estão no painel Aurora.\n\n"
            "Obrigado pelo envio!\n"
            "Gerência · Aurora Data Hub")


@udf.connection(argName="wh", alias="whaurora")
@udf.connection(argName="lh", alias="lhaurora")
@udf.context(argName="ctx")
@udf.function()
def fn_confirmar_recebimento(wh: fn.FabricSqlConnection, lh: fn.FabricLakehouseClient,
                             ctx: fn.UserDataFunctionContext,
                             recebimentoId: str, mensagem: str = "") -> str:
    # nomes de parâmetro sem "_" (regra das User Data Functions)
    recebimento_id = (recebimentoId or "").strip()
    if not recebimento_id:
        raise fn.UserThrownError("Selecione um recebimento na caixa de entrada.")

    con = wh.connect()
    cur = con.cursor()
    try:
        cur.execute("""
            SELECT r.setor, COALESCE(s.nome_setor, r.setor), r.competencia, r.remetente,
                   r.assunto, r.message_id, r.anexos_validos
            FROM gold.fato_recebimentos AS r
            LEFT JOIN gold.dim_setor AS s ON s.setor = r.setor
            WHERE r.recebimento_id = ?""", recebimento_id)
        linha = cur.fetchone()
        if not linha:
            raise fn.UserThrownError(f"Recebimento {recebimento_id} não encontrado na Gold.")
        setor, nome_setor, competencia, remetente, assunto, message_id, anexos = linha

        cur.execute("""SELECT TOP 1 confirmado_em, confirmado_por FROM gold.confirmacoes
                       WHERE recebimento_id = ? ORDER BY confirmado_em DESC""", recebimento_id)
        ja = cur.fetchone()
        if ja:
            return f"{nome_setor} já foi confirmado em {ja[0]:%d/%m/%Y %H:%M} por {ja[1]}. Nada foi enviado de novo."

        padrao = rascunho(nome_setor, anexos, competencia)
        texto = (mensagem or "").strip() or padrao
        editada = texto != padrao

        usuario = (ctx.executing_user or {}).get("PreferredUsername") or "gerência"
        agora_utc = datetime.datetime.now(datetime.timezone.utc)
        agora_brt = (agora_utc - datetime.timedelta(hours=3)).replace(tzinfo=None, microsecond=0)
        pedido_id = str(uuid.uuid4())

        pedido = {
            "pedido_id": pedido_id,
            "tipo": "confirmacao_gerencia",
            "recebimento_id": recebimento_id,
            "message_id": message_id or "",
            "setor": setor,
            "destinatario": remetente,
            "assunto": assunto,
            "mensagem": texto,
            "confirmado_por": usuario,
            "confirmado_em": agora_utc.strftime("%Y-%m-%dT%H:%M:%SZ"),
        }

        # 1) pedido para o la-aurora-envio (Files/entrada-email/_saida/)
        arquivos = lh.connectToFiles()
        arq = arquivos.get_file_client(f"entrada-email/_saida/pedido_{pedido_id}.json")
        arq.upload_data(json.dumps(pedido, ensure_ascii=False).encode("utf-8"), overwrite=True)

        # 2) registro da confirmação (se falhar, desfaz o pedido)
        try:
            cur.execute("""INSERT INTO gold.confirmacoes
                           (confirmacao_id, recebimento_id, setor, competencia, confirmado_em,
                            confirmado_por, mensagem, mensagem_editada, status)
                           VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'na_fila')""",
                        pedido_id, recebimento_id, setor, competencia, agora_brt,
                        usuario, texto[:4000], 1 if editada else 0)
            con.commit()
        except Exception:
            arq.delete_file()
            raise
        finally:
            arq.close()
            arquivos.close()

        return (f"✅ {nome_setor} confirmado. A mensagem{' editada' if editada else ''} "
                f"será enviada ao setor em até 1 minuto.")
    finally:
        cur.close()
        con.close()
