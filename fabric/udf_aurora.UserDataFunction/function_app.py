# udf_aurora · User Data Functions do painel Aurora Data Hub
#
# fn_confirmar_recebimento: botão "Confirmar e enviar mensagem" da página Recebimentos.
#   1. busca o recebimento em gold.fato_recebimentos (wh_aurora);
#   2. monta o rascunho da mensagem (o mesmo texto da medida [Rascunho mensagem] do modelo);
#   3. grava o pedido em lh_aurora Files/entrada-email/_saida/ -> o Logic App la-aurora-envio envia ao setor;
#   4. registra a confirmação em gold.confirmacoes (quem, quando, texto).
#
# fn_enviar_insights: botão "Enviar ao gestor" da página Insights.
#   1. lê os insights do setor/competência em gold.insights;
#   2. monta a mensagem ao gestor (a mesma da medida DAX [Rascunho insights]) ou usa o texto editado;
#   3. grava o pedido em _saida (resposta na conversa do e-mail da planilha) e o envio em gold.insights_envios.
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


def nome_mes(competencia: str) -> str:
    return f"{MESES[int(competencia[5:7]) - 1]}/{competencia[:4]}"


def rascunho_insights(nome_setor: str, competencia: str, linhas: list) -> str:
    """linhas: [(situacao, texto)] em ordem. Manter igual à medida DAX [Rascunho insights]."""
    alertas = [t for sit, t in linhas if sit == "alerta"]
    oks = [t for sit, t in linhas if sit != "alerta"]
    partes = [f"Olá, equipe de {nome_setor}!", "", f"Analisamos os dados de {nome_mes(competencia)} que vocês enviaram."]
    if alertas:
        partes += ["", "Pontos de atenção:"] + alertas
    if oks:
        partes += ["", "Destaques:"] + oks
    partes += ["", "Podemos conversar sobre um plano de ação para esses pontos?" if alertas else "Parabéns pelos resultados!",
               "Gerência · Aurora Data Hub"]
    return chr(10).join(partes)


@udf.connection(argName="wh", alias="whaurora")
@udf.connection(argName="lh", alias="lhaurora")
@udf.context(argName="ctx")
@udf.function()
def fn_enviar_insights(wh: fn.FabricSqlConnection, lh: fn.FabricLakehouseClient,
                       ctx: fn.UserDataFunctionContext,
                       setor: str, competencia: str, mensagem: str = "") -> str:
    setor, competencia = (setor or "").strip(), (competencia or "").strip()
    if not setor or not competencia:
        raise fn.UserThrownError("Selecione um setor e uma competência na lista de análises.")

    con = wh.connect()
    cur = con.cursor()
    try:
        cur.execute("""SELECT situacao, texto FROM gold.insights WHERE setor = ? AND competencia = ? ORDER BY ordem""",
                    setor, competencia)
        linhas = [(r[0], r[1]) for r in cur.fetchall()]
        if not linhas:
            raise fn.UserThrownError(f"Não há insights de {setor} para {competencia}.")
        cur.execute("SELECT nome_setor FROM gold.dim_setor WHERE setor = ?", setor)
        r = cur.fetchone()
        nome_setor = r[0] if r else setor

        cur.execute("""SELECT TOP 1 enviado_em, enviado_por FROM gold.insights_envios
                       WHERE setor = ? AND competencia = ? ORDER BY enviado_em DESC""", setor, competencia)
        ja = cur.fetchone()
        if ja:
            return f"Os insights de {nome_setor} ({competencia}) já foram enviados em {ja[0]:%d/%m/%Y %H:%M} por {ja[1]}."

        # destinatário: e-mail da planilha dessa competência (responde na mesma conversa); senão, o último do setor
        cur.execute("""SELECT TOP 1 remetente, assunto, message_id FROM gold.fato_recebimentos
                       WHERE setor = ? ORDER BY CASE WHEN competencia = ? THEN 0 ELSE 1 END,
                                                CASE WHEN message_id IS NULL THEN 1 ELSE 0 END, recebido_em DESC""",
                    setor, competencia)
        rec = cur.fetchone()
        if not rec or not rec[0]:
            raise fn.UserThrownError(f"Nenhum e-mail de {nome_setor} registrado para saber o destinatário.")
        remetente, assunto, message_id = rec

        padrao = rascunho_insights(nome_setor, competencia, linhas)
        texto = (mensagem or "").strip() or padrao
        editada = texto != padrao
        qtd_alertas = sum(1 for sit, _ in linhas if sit == "alerta")

        usuario = (ctx.executing_user or {}).get("PreferredUsername") or "gerência"
        agora_utc = datetime.datetime.now(datetime.timezone.utc)
        agora_brt = (agora_utc - datetime.timedelta(hours=3)).replace(tzinfo=None, microsecond=0)
        pedido_id = str(uuid.uuid4())
        pedido = {
            "pedido_id": pedido_id,
            "tipo": "insight",
            "recebimento_id": "",
            "message_id": message_id or "",
            "setor": setor,
            "destinatario": remetente,
            "assunto": assunto or f"[Aurora][{nome_setor}] Análise {competencia}",
            "mensagem": texto,
            "confirmado_por": usuario,
            "confirmado_em": agora_utc.strftime("%Y-%m-%dT%H:%M:%SZ"),
        }

        arquivos = lh.connectToFiles()
        arq = arquivos.get_file_client(f"entrada-email/_saida/pedido_{pedido_id}.json")
        arq.upload_data(json.dumps(pedido, ensure_ascii=False).encode("utf-8"), overwrite=True)
        try:
            cur.execute("""INSERT INTO gold.insights_envios
                           (envio_id, setor, competencia, enviado_em, enviado_por, qtd_alertas, mensagem, mensagem_editada, status)
                           VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'na_fila')""",
                        pedido_id, setor, competencia, agora_brt, usuario, qtd_alertas, texto[:4000], 1 if editada else 0)
            con.commit()
        except Exception:
            arq.delete_file()
            raise
        finally:
            arq.close()
            arquivos.close()

        return (f"✅ Insights de {nome_setor} enviados ao gestor{' (mensagem editada)' if editada else ''}. "
                "Chegam por e-mail em até 1 minuto.")
    finally:
        cur.close()
        con.close()
