-- Gold · Registros do Logic App (e-mails recebidos e mensagens enviadas)
-- Lê lh_aurora.bronze.log_emails / log_mensagens (criadas pelo notebook 01_bronze_ingestao)
-- e monta as tabelas da página "Recebimentos" do relatório.
-- Horários convertidos de UTC para Brasília (UTC-3, sem horário de verão).
-- Competência = mês de referência dos dados (AAAA-MM), tirado do nome do anexo ou do assunto.
-- Uso: EXEC gold.sp_carregar_registros;  (chamada no fim de gold.sp_carregar_gold)

CREATE OR ALTER PROCEDURE gold.sp_carregar_registros
AS
BEGIN
    SET NOCOUNT ON;

    DROP TABLE IF EXISTS gold.fato_recebimentos;
    DROP TABLE IF EXISTS gold.fato_mensagens;
    DROP TABLE IF EXISTS gold.dim_setor;

    ------------------------------------------------------------------ dim_setor (lista fixa: quem deve enviar todo mês)
    CREATE TABLE gold.dim_setor AS
    SELECT CAST(setor AS varchar(20)) AS setor,
           CAST(nome  AS varchar(20)) AS nome_setor,
           ordem
    FROM (VALUES ('vendas', 'Vendas', 1), ('logistica', 'Logística', 2), ('financeiro', 'Financeiro', 3),
                 ('rh', 'RH', 4), ('marketing', 'Marketing', 5)) AS s(setor, nome, ordem);

    ------------------------------------------------------------------ fato_recebimentos (grão: e-mail recebido)
    CREATE TABLE gold.fato_recebimentos AS
    WITH base AS (
        SELECT
            DATEADD(hour, -3, CAST(LEFT(recebido_em, 19)   AS datetime2(0))) AS recebido_em,
            DATEADD(hour, -3, CAST(LEFT(processado_em, 19) AS datetime2(0))) AS processado_em,
            LOWER(setor) AS setor,
            remetente, assunto, message_id, anexos_validos, anexos_invalidos, status, execucao,
            COALESCE(NULLIF(anexos_validos, ''), '') + ' ' + COALESCE(assunto, '') AS texto_busca
        FROM lh_aurora.bronze.log_emails
    )
    SELECT
        CAST(execucao AS varchar(60))                                   AS recebimento_id,
        recebido_em,
        processado_em,
        CAST(CONVERT(char(8), recebido_em, 112) AS int)                 AS data_recebimento_key,
        CAST(CASE WHEN PATINDEX('%20[0-9][0-9]-[01][0-9]%', texto_busca) > 0
                  THEN SUBSTRING(texto_busca, PATINDEX('%20[0-9][0-9]-[01][0-9]%', texto_busca), 7)
             END AS varchar(7))                                         AS competencia,
        CAST(CASE WHEN PATINDEX('%20[0-9][0-9]-[01][0-9]%', texto_busca) > 0
                  THEN REPLACE(SUBSTRING(texto_busca, PATINDEX('%20[0-9][0-9]-[01][0-9]%', texto_busca), 7), '-', '') + '01'
             END AS int)                                                AS competencia_key,  -- 1º dia do mês -> dim_data
        CAST(setor AS varchar(20))                                      AS setor,
        CAST(remetente AS varchar(200))                                 AS remetente,
        CAST(assunto AS varchar(300))                                   AS assunto,
        CAST(message_id AS varchar(400))                                AS message_id,       -- ID do e-mail no Outlook (para responder na mesma conversa)
        CAST(COALESCE(anexos_validos, '') AS varchar(1000))             AS anexos_validos,
        CAST(COALESCE(anexos_invalidos, '') AS varchar(1000))           AS anexos_invalidos,
        CASE WHEN COALESCE(anexos_validos, '') = '' THEN 0
             ELSE LEN(anexos_validos) - LEN(REPLACE(anexos_validos, ',', '')) + 1 END   AS qtd_anexos_validos,
        CASE WHEN COALESCE(anexos_invalidos, '') = '' THEN 0
             ELSE LEN(anexos_invalidos) - LEN(REPLACE(anexos_invalidos, ',', '')) + 1 END AS qtd_anexos_invalidos,
        CAST(status AS varchar(20))                                     AS status,
        DATEDIFF(second, recebido_em, processado_em)                    AS segundos_ate_confirmacao
    FROM base;

    ------------------------------------------------------------------ fato_mensagens (grão: mensagem automática enviada)
    CREATE TABLE gold.fato_mensagens AS
    WITH base AS (
        SELECT
            DATEADD(hour, -3, CAST(LEFT(enviado_em, 19) AS datetime2(0))) AS enviado_em,
            LOWER(setor) AS setor, tipo, canal, destinatario, assunto, texto, status, origem, execucao
        FROM lh_aurora.bronze.log_mensagens
    )
    SELECT
        CAST(execucao AS varchar(60))                                   AS execucao,
        enviado_em,
        CAST(CONVERT(char(8), enviado_em, 112) AS int)                  AS data_envio_key,
        CAST(CASE WHEN PATINDEX('%20[0-9][0-9]-[01][0-9]%', assunto) > 0
                  THEN SUBSTRING(assunto, PATINDEX('%20[0-9][0-9]-[01][0-9]%', assunto), 7)
             END AS varchar(7))                                         AS competencia,
        CAST(setor AS varchar(20))                                      AS setor,
        CAST(tipo AS varchar(40))                                       AS tipo,
        CAST(CASE tipo
                 WHEN 'confirmacao_recebimento' THEN 'Resposta automática'   -- até dez/2026, antes da confirmação pela gerência
                 WHEN 'confirmacao_gerencia'    THEN 'Confirmação da gerência'
                 WHEN 'insight'                 THEN 'Insight'
                 WHEN 'alerta'                  THEN 'Alerta'
                 WHEN 'cobranca'                THEN 'Cobrança'
                 ELSE tipo END AS varchar(40))                          AS tipo_nome,
        CAST(canal AS varchar(20))                                      AS canal,
        CAST(destinatario AS varchar(200))                              AS destinatario,
        CAST(assunto AS varchar(300))                                   AS assunto,
        CAST(texto AS varchar(4000))                                    AS texto,
        CAST(status AS varchar(20))                                     AS status,
        CAST(origem AS varchar(100))                                    AS origem
    FROM base;
END;
