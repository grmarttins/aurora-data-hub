-- Gold · Insights para o gestor de cada setor, a partir da planilha que o setor enviou
-- Uma linha por setor × competência × indicador. A gerência revisa na página "Insights" do painel e decide
-- se envia a mensagem ao gestor (botão -> função fn_enviar_insights -> Logic App la-aurora-envio).
--
-- Base de comparação: média dos 3 meses anteriores (ou das 4 semanas anteriores, no faturamento semanal).
-- Única meta existente nos dados: o orçado do Financeiro.
--
--   setor       ordem indicador                         melhor quando
--   vendas      1     faturamento da última semana      maior
--   vendas      2     faturamento do mês                maior
--   logistica   1     % de entregas no prazo            maior
--   logistica   2     frete por kg                      menor
--   financeiro  1     despesa realizada vs orçada       menor
--   financeiro  2     valores em atraso                 menor
--   rh          1     turnover                          menor
--   rh          2     horas extras                      menor
--   marketing   1     custo por lead (CPL)              menor
--   marketing   2     conversão de leads                maior
--
-- situacao: 'alerta' (pior que a base) ou 'ok'. Linhas sem base de comparação (primeiro mês) ficam de fora.
-- gold.insights é recriada a cada carga; os envios ficam em gold.insights_envios (não é recriada).
-- Uso: EXEC gold.sp_gerar_insights;  (chamada no fim de gold.sp_carregar_gold)

IF OBJECT_ID('gold.insights_envios') IS NULL
CREATE TABLE gold.insights_envios (
    envio_id         varchar(36)   NOT NULL,   -- = pedido_id do JSON gravado em _saida
    setor            varchar(20)   NOT NULL,
    competencia      varchar(7)    NOT NULL,
    enviado_em       datetime2(0)  NULL,       -- horário de Brasília
    enviado_por      varchar(200)  NULL,
    qtd_alertas      int           NULL,
    mensagem         varchar(4000) NULL,
    mensagem_editada bit           NULL,
    status           varchar(20)   NULL        -- 'na_fila'
);
GO

CREATE OR ALTER PROCEDURE gold.sp_gerar_insights
AS
BEGIN
    SET NOCOUNT ON;

    DROP TABLE IF EXISTS gold.insights;

    CREATE TABLE gold.insights AS
    WITH
    ------------------------------------------------------------------ Vendas
    vm AS (
        SELECT d.ano_mes, SUM(v.valor_total) AS val
        FROM gold.fato_vendas v JOIN gold.dim_data d ON d.data_key = v.data_key
        WHERE v.status = 'Faturado' GROUP BY d.ano_mes
    ),
    vs AS (   -- semanas completas (segunda a domingo)
        SELECT DATEADD(day, -((DATEPART(weekday, d.data) + @@DATEFIRST - 2) % 7), d.data) AS seg,
               SUM(v.valor_total) AS val, COUNT(DISTINCT d.data) AS dias
        FROM gold.fato_vendas v JOIN gold.dim_data d ON d.data_key = v.data_key
        WHERE v.status = 'Faturado'
        GROUP BY DATEADD(day, -((DATEPART(weekday, d.data) + @@DATEFIRST - 2) % 7), d.data)
        HAVING COUNT(DISTINCT d.data) = 7
    ),
    vs2 AS (
        SELECT seg, val,
               AVG(val) OVER (ORDER BY seg ROWS BETWEEN 4 PRECEDING AND 1 PRECEDING)   AS ref,
               COUNT(*) OVER (ORDER BY seg ROWS BETWEEN 4 PRECEDING AND 1 PRECEDING)   AS nref,
               ROW_NUMBER() OVER (PARTITION BY CONVERT(char(7), seg, 126) ORDER BY seg DESC) AS ult
        FROM vs
    ),
    ------------------------------------------------------------------ Logística (mês do envio)
    lm AS (
        SELECT d.ano_mes, AVG(CAST(e.no_prazo AS decimal(18,4))) AS prazo,
               SUM(e.custo_frete) / NULLIF(SUM(e.peso_kg), 0) AS fkg
        FROM gold.fato_entregas e JOIN gold.dim_data d ON d.data_key = e.data_envio_key
        GROUP BY d.ano_mes
    ),
    lt AS (   -- transportadora: participação nos atrasos e frete/kg
        SELECT d.ano_mes, e.transportadora,
               CAST(SUM(CASE WHEN e.no_prazo = 0 THEN 1 ELSE 0 END) AS decimal(18,4))
                   / NULLIF(SUM(SUM(CASE WHEN e.no_prazo = 0 THEN 1 ELSE 0 END)) OVER (PARTITION BY d.ano_mes), 0) AS part_atraso,
               SUM(e.custo_frete) / NULLIF(SUM(e.peso_kg), 0) AS fkg
        FROM gold.fato_entregas e JOIN gold.dim_data d ON d.data_key = e.data_envio_key
        GROUP BY d.ano_mes, e.transportadora
    ),
    ------------------------------------------------------------------ Financeiro
    fd AS (
        SELECT d.ano_mes, SUM(f.valor_realizado) AS real, SUM(f.valor_orcado) AS orc
        FROM gold.fato_financeiro f JOIN gold.dim_data d ON d.data_key = f.data_key
        WHERE f.tipo = 'Despesa' GROUP BY d.ano_mes
    ),
    fc AS (   -- centro de custo com maior estouro
        SELECT d.ano_mes, f.centro_custo, SUM(f.valor_realizado - f.valor_orcado) AS desvio,
               ROW_NUMBER() OVER (PARTITION BY d.ano_mes ORDER BY SUM(f.valor_realizado - f.valor_orcado) DESC) AS rn
        FROM gold.fato_financeiro f JOIN gold.dim_data d ON d.data_key = f.data_key
        WHERE f.tipo = 'Despesa' GROUP BY d.ano_mes, f.centro_custo
    ),
    fa AS (
        SELECT d.ano_mes, SUM(CASE WHEN f.status = 'Atrasado' THEN f.valor_realizado ELSE 0 END) AS atraso,
               SUM(CASE WHEN f.status = 'Atrasado' THEN 1 ELSE 0 END) AS qtd
        FROM gold.fato_financeiro f JOIN gold.dim_data d ON d.data_key = f.data_key
        GROUP BY d.ano_mes
    ),
    ------------------------------------------------------------------ RH
    rm AS (
        SELECT d.ano_mes,
               CAST(SUM(CAST(r.desligado_no_mes AS int)) AS decimal(18,4))
                   / NULLIF(SUM(CAST(r.ativo_fim_mes AS int)) + SUM(CAST(r.desligado_no_mes AS int)), 0) AS turnover,
               CAST(SUM(r.horas_extras) AS decimal(18,4)) AS he
        FROM gold.fato_rh r JOIN gold.dim_data d ON d.data_key = r.data_key
        GROUP BY d.ano_mes
    ),
    rd AS (
        SELECT d.ano_mes, r.departamento,
               ROW_NUMBER() OVER (PARTITION BY d.ano_mes ORDER BY SUM(CAST(r.desligado_no_mes AS int)) DESC) AS rn_desl,
               SUM(CAST(r.desligado_no_mes AS int)) AS desl,
               ROW_NUMBER() OVER (PARTITION BY d.ano_mes ORDER BY SUM(r.horas_extras) DESC) AS rn_he,
               CAST(SUM(r.horas_extras) AS decimal(18,4)) / NULLIF(SUM(SUM(r.horas_extras)) OVER (PARTITION BY d.ano_mes), 0) AS part_he
        FROM gold.fato_rh r JOIN gold.dim_data d ON d.data_key = r.data_key
        GROUP BY d.ano_mes, r.departamento
    ),
    ------------------------------------------------------------------ Marketing
    mm AS (
        SELECT d.ano_mes, SUM(m.investimento) / NULLIF(SUM(m.leads), 0) AS cpl,
               CAST(SUM(m.conversoes) AS decimal(18,4)) / NULLIF(SUM(m.leads), 0) AS conv
        FROM gold.fato_marketing m JOIN gold.dim_data d ON d.data_key = m.data_key
        GROUP BY d.ano_mes
    ),
    mc AS (
        SELECT d.ano_mes, c.campanha, c.canal,
               SUM(m.investimento) / NULLIF(SUM(m.leads), 0) AS cpl,
               CAST(SUM(m.conversoes) AS decimal(18,4)) / NULLIF(SUM(m.leads), 0) AS conv
        FROM gold.fato_marketing m
        JOIN gold.dim_data d     ON d.data_key = m.data_key
        JOIN gold.dim_campanha c ON c.campanha_key = m.campanha_key
        GROUP BY d.ano_mes, c.campanha, c.canal
    ),
    mcan AS (
        SELECT d.ano_mes, c.canal,
               CAST(SUM(m.conversoes) AS decimal(18,4)) / NULLIF(SUM(m.leads), 0) AS conv,
               ROW_NUMBER() OVER (PARTITION BY d.ano_mes ORDER BY CAST(SUM(m.conversoes) AS decimal(18,4)) / NULLIF(SUM(m.leads), 0)) AS rn
        FROM gold.fato_marketing m
        JOIN gold.dim_data d     ON d.data_key = m.data_key
        JOIN gold.dim_campanha c ON c.campanha_key = m.campanha_key
        GROUP BY d.ano_mes, c.canal
    ),
    ------------------------------------------------------------------ indicadores (valor, base, sentido, detalhe)
    ind AS (
        SELECT 'vendas' AS setor, CONVERT(char(7), seg, 126) AS competencia, 1 AS ordem, 'Faturamento da semana' AS indicador,
               CAST(val AS float) AS valor, CAST(ref AS float) AS referencia, 1 AS melhor,   -- float: o UNION não trunca as casas decimais
               CAST(CONCAT(FORMAT(seg, 'dd/MM'), '–', FORMAT(DATEADD(day, 6, seg), 'dd/MM')) AS varchar(200)) AS detalhe
        FROM vs2 WHERE ult = 1 AND nref = 4 AND MONTH(seg) = MONTH(DATEADD(day, 6, seg))
        UNION ALL
        SELECT 'vendas', ano_mes, 2, 'Faturamento do mês', val,
               AVG(val) OVER (ORDER BY ano_mes ROWS BETWEEN 3 PRECEDING AND 1 PRECEDING), 1, NULL
        FROM vm
        UNION ALL
        SELECT 'logistica', l.ano_mes, 1, 'Entregas no prazo', l.prazo,
               AVG(l.prazo) OVER (ORDER BY l.ano_mes ROWS BETWEEN 3 PRECEDING AND 1 PRECEDING), 1,
               (SELECT TOP 1 CONCAT(t.transportadora, ' (', FORMAT(t.part_atraso, '0%', 'pt-BR'), ' dos atrasos)')
                FROM lt t WHERE t.ano_mes = l.ano_mes ORDER BY t.part_atraso DESC)
        FROM lm l
        UNION ALL
        SELECT 'logistica', l.ano_mes, 2, 'Frete por kg', l.fkg,
               AVG(l.fkg) OVER (ORDER BY l.ano_mes ROWS BETWEEN 3 PRECEDING AND 1 PRECEDING), -1,
               (SELECT TOP 1 CONCAT(t.transportadora, ' (R$ ', FORMAT(t.fkg, 'N2', 'pt-BR'), '/kg)')
                FROM lt t WHERE t.ano_mes = l.ano_mes ORDER BY t.fkg DESC)
        FROM lm l
        UNION ALL
        SELECT 'financeiro', f.ano_mes, 1, 'Despesas vs orçado', f.real, f.orc, -1,
               (SELECT CONCAT(c.centro_custo, ' (R$ ', FORMAT(c.desvio / 1000, 'N1', 'pt-BR'), ' mil acima)')
                FROM fc c WHERE c.ano_mes = f.ano_mes AND c.rn = 1 AND c.desvio > 0)
        FROM fd f
        UNION ALL
        SELECT 'financeiro', ano_mes, 2, 'Valores em atraso', atraso,
               AVG(atraso) OVER (ORDER BY ano_mes ROWS BETWEEN 3 PRECEDING AND 1 PRECEDING), -1, CAST(qtd AS varchar(20))
        FROM fa
        UNION ALL
        SELECT 'rh', r.ano_mes, 1, 'Turnover', r.turnover,
               AVG(r.turnover) OVER (ORDER BY r.ano_mes ROWS BETWEEN 3 PRECEDING AND 1 PRECEDING), -1,
               (SELECT CONCAT(x.departamento, ' (', x.desl, ')') FROM rd x WHERE x.ano_mes = r.ano_mes AND x.rn_desl = 1 AND x.desl > 0)
        FROM rm r
        UNION ALL
        SELECT 'rh', r.ano_mes, 2, 'Horas extras', r.he,
               AVG(r.he) OVER (ORDER BY r.ano_mes ROWS BETWEEN 3 PRECEDING AND 1 PRECEDING), -1,
               (SELECT CONCAT(x.departamento, ' (', FORMAT(x.part_he, '0%', 'pt-BR'), ' das horas)') FROM rd x WHERE x.ano_mes = r.ano_mes AND x.rn_he = 1)
        FROM rm r
        UNION ALL
        SELECT 'marketing', m.ano_mes, 1, 'Custo por lead', m.cpl,
               AVG(m.cpl) OVER (ORDER BY m.ano_mes ROWS BETWEEN 3 PRECEDING AND 1 PRECEDING), -1,
               (SELECT TOP 1 CONCAT(c.campanha, ' (R$ ', FORMAT(c.cpl, 'N2', 'pt-BR'), ')') FROM mc c WHERE c.ano_mes = m.ano_mes ORDER BY c.cpl DESC)
        FROM mm m
        UNION ALL
        SELECT 'marketing', m.ano_mes, 2, 'Conversão de leads', m.conv,
               AVG(m.conv) OVER (ORDER BY m.ano_mes ROWS BETWEEN 3 PRECEDING AND 1 PRECEDING), 1,
               (SELECT CONCAT(c.canal, ' (', FORMAT(c.conv, '0.0%', 'pt-BR'), ')') FROM mcan c WHERE c.ano_mes = m.ano_mes AND c.rn = 1)
        FROM mm m
    ),
    -- competências válidas: meses com vendas (a logística tem envios que caem no mês seguinte)
    base AS (
        SELECT i.*, (i.valor - i.referencia) / NULLIF(i.referencia, 0) AS variacao,
               CASE WHEN (i.valor - i.referencia) * i.melhor < 0 THEN 1 ELSE 0 END AS pior,
               LOWER(FORMAT(DATEFROMPARTS(CAST(LEFT(i.competencia, 4) AS int), CAST(RIGHT(i.competencia, 2) AS int), 1), 'MMMM/yyyy', 'pt-BR')) AS mes
        FROM ind i
        WHERE i.referencia IS NOT NULL AND i.referencia <> 0 AND i.competencia IN (SELECT ano_mes FROM vm)
    )
    SELECT
        CAST(b.setor AS varchar(20))                                       AS setor,
        CAST(b.competencia AS varchar(7))                                  AS competencia,
        CAST(REPLACE(b.competencia, '-', '') + '01' AS int)                AS competencia_key,
        b.ordem,
        CAST(b.indicador AS varchar(60))                                   AS indicador,
        CAST(CASE WHEN b.pior = 1 THEN 'alerta' ELSE 'ok' END AS varchar(10)) AS situacao,
        CAST(b.valor AS decimal(18,6))                                     AS valor,
        CAST(b.referencia AS decimal(18,6))                                AS referencia,
        CAST(b.variacao AS decimal(18,6))                                  AS variacao,
        CAST(CONCAT(CASE WHEN b.pior = 1 THEN N'⚠️ ' ELSE N'✅ ' END,
          CASE b.setor + '|' + CAST(b.ordem AS varchar(1))
            WHEN 'vendas|1' THEN CONCAT('Faturamento da semana ', b.detalhe, ': R$ ', f.kv, ', ', f.pabs,
                 CASE WHEN b.pior = 1 THEN ' abaixo' ELSE ' acima' END, ' da média das 4 semanas anteriores (R$ ', f.kr, ').',
                 CASE WHEN b.pior = 1 THEN CONCAT(' Precisamos de +', FORMAT((b.referencia - b.valor) / b.valor, '0%', 'pt-BR'), ' para voltar ao patamar.') END)
            WHEN 'vendas|2' THEN CONCAT('Faturamento de ', b.mes, ': R$ ', f.kv, ', ', f.pabs,
                 CASE WHEN b.pior = 1 THEN ' abaixo' ELSE ' acima' END, ' da média dos 3 meses anteriores (R$ ', f.kr, ').',
                 CASE WHEN b.pior = 1 THEN CONCAT(' Faltaram R$ ', FORMAT((b.referencia - b.valor) / 1000, 'N1', 'pt-BR'), ' mil para a média.') END)
            WHEN 'logistica|1' THEN CONCAT('Entregas no prazo em ', b.mes, ': ', FORMAT(b.valor, '0.0%', 'pt-BR'), ' (média ', FORMAT(b.referencia, '0.0%', 'pt-BR'), ').',
                 CASE WHEN b.pior = 1 THEN CONCAT(' Precisamos de +', FORMAT((b.referencia - b.valor) * 100, '0.0', 'pt-BR'), ' p.p.; quem mais atrasou: ', b.detalhe, '.') END)
            WHEN 'logistica|2' THEN CONCAT('Frete médio de R$ ', FORMAT(b.valor, 'N2', 'pt-BR'), '/kg em ', b.mes, ' (média R$ ', FORMAT(b.referencia, 'N2', 'pt-BR'), '/kg, ', f.psin, ').',
                 CASE WHEN b.pior = 1 THEN CONCAT(' Transportadora mais cara: ', b.detalhe, '.') END)
            WHEN 'financeiro|1' THEN CONCAT('Despesas de ', b.mes, ': R$ ', f.kv, ', ', f.pabs,
                 CASE WHEN b.pior = 1 THEN CONCAT(' acima do orçado (R$ ', FORMAT((b.valor - b.referencia) / 1000, 'N1', 'pt-BR'), ' mil a mais).')
                      ELSE CONCAT(' abaixo do orçado (R$ ', FORMAT((b.referencia - b.valor) / 1000, 'N1', 'pt-BR'), ' mil de folga).') END,
                 CASE WHEN b.pior = 1 AND b.detalhe IS NOT NULL THEN CONCAT(' Maior desvio: ', b.detalhe, '.') END)
            WHEN 'financeiro|2' THEN CONCAT('Valores em atraso em ', b.mes, ': R$ ', f.kv, ' (', b.detalhe, ' lançamentos), ', f.psin, ' vs média dos 3 meses anteriores.')
            WHEN 'rh|1' THEN CONCAT('Turnover de ', FORMAT(b.valor, '0.0%', 'pt-BR'), ' em ', b.mes, ' (média ', FORMAT(b.referencia, '0.0%', 'pt-BR'), ').',
                 CASE WHEN b.pior = 1 AND b.detalhe IS NOT NULL THEN CONCAT(' Mais desligamentos: ', b.detalhe, '.') END)
            WHEN 'rh|2' THEN CONCAT('Horas extras em ', b.mes, ': ', FORMAT(b.valor, 'N0', 'pt-BR'), ' h, ', f.pabs,
                 CASE WHEN b.pior = 1 THEN ' acima' ELSE ' abaixo' END, ' da média (', FORMAT(b.referencia, 'N0', 'pt-BR'), ' h).',
                 CASE WHEN b.pior = 1 THEN CONCAT(' Maior volume: ', b.detalhe, '.') END)
            WHEN 'marketing|1' THEN CONCAT('Custo por lead de R$ ', FORMAT(b.valor, 'N2', 'pt-BR'), ' em ', b.mes, ' (média R$ ', FORMAT(b.referencia, 'N2', 'pt-BR'), ', ', f.psin, ').',
                 CASE WHEN b.pior = 1 THEN CONCAT(' Campanha com CPL mais alto: ', b.detalhe, '.') END)
            WHEN 'marketing|2' THEN CONCAT('Conversão de leads em ', FORMAT(b.valor, '0.0%', 'pt-BR'), ' em ', b.mes, ' (média ', FORMAT(b.referencia, '0.0%', 'pt-BR'), ').',
                 CASE WHEN b.pior = 1 THEN CONCAT(' Precisamos de +', FORMAT((b.referencia - b.valor) * 100, '0.0', 'pt-BR'), ' p.p.; canal com menor conversão: ', b.detalhe, '.') END)
          END) AS varchar(500))                                           AS texto,
        DATEADD(hour, -3, CAST(SYSUTCDATETIME() AS datetime2(0)))          AS gerado_em
    FROM base b
    CROSS APPLY (SELECT
        CONCAT(FORMAT(b.valor / 1000, CASE WHEN ABS(b.valor) >= 100000 THEN 'N0' ELSE 'N1' END, 'pt-BR'), ' mil')      AS kv,
        CONCAT(FORMAT(b.referencia / 1000, CASE WHEN ABS(b.referencia) >= 100000 THEN 'N0' ELSE 'N1' END, 'pt-BR'), ' mil') AS kr,
        FORMAT(ABS(b.variacao), '0.0%', 'pt-BR')                                                                       AS pabs,
        FORMAT(b.variacao, '+0.0%;-0.0%', 'pt-BR')                                                                     AS psin
    ) f;
END;
