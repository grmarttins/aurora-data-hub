-- Gold · Star Schema da Distribuidora Aurora
-- Lê a Silver do Lakehouse (lh_aurora.silver.*) e reconstrói dimensões e fatos no Warehouse.
-- Carga completa (DROP + CTAS): rápida com esse volume e idempotente.
-- Uso: EXEC gold.sp_carregar_gold;

CREATE OR ALTER PROCEDURE gold.sp_carregar_gold
AS
BEGIN
    SET NOCOUNT ON;

    DECLARE @inicio date = '2025-01-01';
    DECLARE @fim    date = '2027-12-31';

    -- Fatos primeiro (dependem das dimensões apenas na leitura, mas são recriados depois delas)
    DROP TABLE IF EXISTS gold.fato_vendas;
    DROP TABLE IF EXISTS gold.fato_entregas;
    DROP TABLE IF EXISTS gold.fato_financeiro;
    DROP TABLE IF EXISTS gold.fato_rh;
    DROP TABLE IF EXISTS gold.fato_marketing;
    DROP TABLE IF EXISTS gold.dim_data;
    DROP TABLE IF EXISTS gold.dim_filial;
    DROP TABLE IF EXISTS gold.dim_cliente;
    DROP TABLE IF EXISTS gold.dim_produto;
    DROP TABLE IF EXISTS gold.dim_vendedor;
    DROP TABLE IF EXISTS gold.dim_campanha;

    ------------------------------------------------------------------ dim_data
    CREATE TABLE gold.dim_data AS
    WITH d AS (SELECT n FROM (VALUES (0),(1),(2),(3),(4),(5),(6),(7),(8),(9)) AS v(n)),
    numeros AS (
        SELECT a.n + b.n * 10 + c.n * 100 + e.n * 1000 AS n
        FROM d a CROSS JOIN d b CROSS JOIN d c CROSS JOIN d e
    ),
    dias AS (
        SELECT DATEADD(day, n, @inicio) AS data
        FROM numeros
        WHERE DATEADD(day, n, @inicio) <= @fim
    )
    SELECT
        CAST(CONVERT(char(8), data, 112) AS int)            AS data_key,
        data,
        YEAR(data)                                          AS ano,
        DATEPART(quarter, data)                             AS trimestre,
        MONTH(data)                                         AS mes,
        CAST(CASE MONTH(data)
            WHEN 1 THEN 'Janeiro'  WHEN 2 THEN 'Fevereiro' WHEN 3 THEN 'Março'
            WHEN 4 THEN 'Abril'    WHEN 5 THEN 'Maio'      WHEN 6 THEN 'Junho'
            WHEN 7 THEN 'Julho'    WHEN 8 THEN 'Agosto'    WHEN 9 THEN 'Setembro'
            WHEN 10 THEN 'Outubro' WHEN 11 THEN 'Novembro' ELSE 'Dezembro'
        END AS varchar(10))                                 AS nome_mes,
        CAST(CONVERT(char(7), data, 120) AS varchar(7))     AS ano_mes,
        DAY(data)                                           AS dia,
        DATEPART(weekday, data)                             AS dia_semana_num,  -- 1 = domingo
        CAST(CASE DATEPART(weekday, data)
            WHEN 1 THEN 'Domingo' WHEN 2 THEN 'Segunda' WHEN 3 THEN 'Terça'
            WHEN 4 THEN 'Quarta'  WHEN 5 THEN 'Quinta'  WHEN 6 THEN 'Sexta'
            ELSE 'Sábado'
        END AS varchar(10))                                 AS dia_semana,
        CAST(CASE WHEN DATEPART(weekday, data) IN (1, 7) THEN 0 ELSE 1 END AS bit) AS dia_util
    FROM dias;

    ------------------------------------------------------------------ dim_filial
    CREATE TABLE gold.dim_filial AS
    WITH filiais AS (
        SELECT filial FROM lh_aurora.silver.vendas
        UNION SELECT filial_origem FROM lh_aurora.silver.logistica
        UNION SELECT filial FROM lh_aurora.silver.financeiro
        UNION SELECT filial FROM lh_aurora.silver.rh
    )
    SELECT
        CAST(ROW_NUMBER() OVER (ORDER BY filial) AS int)    AS filial_key,
        CAST(filial AS varchar(50))                         AS filial,
        CAST(LEFT(filial, 2) AS varchar(2))                 AS uf,
        CAST(CASE LEFT(filial, 2)
            WHEN 'SP' THEN 'Sudeste' WHEN 'RJ' THEN 'Sudeste' WHEN 'MG' THEN 'Sudeste' WHEN 'ES' THEN 'Sudeste'
            WHEN 'PR' THEN 'Sul'     WHEN 'SC' THEN 'Sul'     WHEN 'RS' THEN 'Sul'
            WHEN 'BA' THEN 'Nordeste' WHEN 'PE' THEN 'Nordeste' WHEN 'CE' THEN 'Nordeste'
            ELSE 'Centro-Oeste'
        END AS varchar(20))                                 AS regiao
    FROM filiais
    WHERE filial IS NOT NULL;

    ------------------------------------------------------------------ dim_cliente
    CREATE TABLE gold.dim_cliente AS
    SELECT
        CAST(ROW_NUMBER() OVER (ORDER BY cliente) AS int)   AS cliente_key,
        CAST(cliente AS varchar(200))                       AS cliente
    FROM (SELECT DISTINCT cliente FROM lh_aurora.silver.vendas WHERE cliente IS NOT NULL) AS c;

    ------------------------------------------------------------------ dim_produto
    CREATE TABLE gold.dim_produto AS
    SELECT
        CAST(ROW_NUMBER() OVER (ORDER BY produto) AS int)   AS produto_key,
        CAST(produto AS varchar(100))                       AS produto,
        CAST(categoria AS varchar(50))                      AS categoria
    FROM (SELECT DISTINCT produto, categoria FROM lh_aurora.silver.vendas WHERE produto IS NOT NULL) AS p;

    ------------------------------------------------------------------ dim_vendedor
    CREATE TABLE gold.dim_vendedor AS
    SELECT
        CAST(ROW_NUMBER() OVER (ORDER BY vendedor) AS int)  AS vendedor_key,
        CAST(vendedor AS varchar(100))                      AS vendedor
    FROM (SELECT DISTINCT vendedor FROM lh_aurora.silver.vendas WHERE vendedor IS NOT NULL) AS v;

    ------------------------------------------------------------------ dim_campanha
    CREATE TABLE gold.dim_campanha AS
    SELECT
        CAST(ROW_NUMBER() OVER (ORDER BY campanha_id) AS int) AS campanha_key,
        CAST(campanha_id AS varchar(20))                    AS campanha_id,
        CAST(campanha AS varchar(100))                      AS campanha,
        CAST(canal AS varchar(50))                          AS canal
    FROM (SELECT DISTINCT campanha_id, campanha, canal FROM lh_aurora.silver.marketing) AS m;

    ------------------------------------------------------------------ fato_vendas (grão: item do pedido)
    CREATE TABLE gold.fato_vendas AS
    SELECT
        CAST(v.pedido_id AS varchar(20))                    AS pedido_id,
        CAST(CONVERT(char(8), v.data_pedido, 112) AS int)   AS data_key,
        c.cliente_key,
        p.produto_key,
        f.filial_key,
        vd.vendedor_key,
        CAST(v.canal AS varchar(30))                        AS canal,
        CAST(v.status AS varchar(20))                       AS status,
        v.quantidade,
        CAST(v.preco_unitario AS decimal(18, 2))            AS preco_unitario,
        CAST(v.desconto_pct AS decimal(18, 2))              AS desconto_pct,
        CAST(v.valor_total AS decimal(18, 2))               AS valor_total
    FROM lh_aurora.silver.vendas AS v
    LEFT JOIN gold.dim_cliente  AS c  ON c.cliente   = v.cliente
    LEFT JOIN gold.dim_produto  AS p  ON p.produto   = v.produto
    LEFT JOIN gold.dim_filial   AS f  ON f.filial    = v.filial
    LEFT JOIN gold.dim_vendedor AS vd ON vd.vendedor = v.vendedor;

    ------------------------------------------------------------------ fato_entregas (grão: entrega)
    CREATE TABLE gold.fato_entregas AS
    SELECT
        CAST(l.entrega_id AS varchar(30))                   AS entrega_id,
        CAST(l.pedido_id AS varchar(20))                    AS pedido_id,
        CAST(CONVERT(char(8), l.data_envio, 112) AS int)    AS data_envio_key,
        CAST(CONVERT(char(8), l.data_prevista, 112) AS int) AS data_prevista_key,
        CAST(CONVERT(char(8), l.data_entrega, 112) AS int)  AS data_entrega_key,  -- nulo = em trânsito
        f.filial_key,
        CAST(l.uf_destino AS varchar(2))                    AS uf_destino,
        CAST(l.transportadora AS varchar(50))               AS transportadora,
        CAST(l.status_entrega AS varchar(30))               AS status_entrega,
        CAST(l.peso_kg AS decimal(18, 2))                   AS peso_kg,
        CAST(l.custo_frete AS decimal(18, 2))               AS custo_frete,
        l.dias_atraso,
        CAST(CASE WHEN l.data_entrega IS NOT NULL AND l.data_entrega <= l.data_prevista THEN 1 ELSE 0 END AS int) AS no_prazo
    FROM lh_aurora.silver.logistica AS l
    LEFT JOIN gold.dim_filial AS f ON f.filial = l.filial_origem;

    ------------------------------------------------------------------ fato_financeiro (grão: lançamento)
    CREATE TABLE gold.fato_financeiro AS
    SELECT
        CAST(CONVERT(char(8), fi.data_vencimento, 112) AS int) AS data_key,
        f.filial_key,
        CAST(fi.tipo AS varchar(20))                        AS tipo,
        CAST(fi.centro_custo AS varchar(30))                AS centro_custo,
        CAST(fi.categoria AS varchar(50))                   AS categoria,
        CAST(fi.forma_pagamento AS varchar(30))             AS forma_pagamento,
        CAST(fi.status AS varchar(20))                      AS status,
        CAST(fi.valor_orcado AS decimal(18, 2))             AS valor_orcado,
        CAST(fi.valor_realizado AS decimal(18, 2))          AS valor_realizado
    FROM lh_aurora.silver.financeiro AS fi
    LEFT JOIN gold.dim_filial AS f ON f.filial = fi.filial;

    ------------------------------------------------------------------ fato_rh (grão: funcionário x mês, snapshot)
    CREATE TABLE gold.fato_rh AS
    SELECT
        CAST(CONVERT(char(8), r.mes_ref, 112) AS int)       AS data_key,
        f.filial_key,
        CAST(r.matricula AS varchar(10))                    AS matricula,
        CAST(r.nome AS varchar(100))                        AS nome,
        CAST(r.cargo AS varchar(50))                        AS cargo,
        CAST(r.departamento AS varchar(30))                 AS departamento,
        CAST(r.salario AS decimal(18, 2))                   AS salario,
        r.data_admissao,
        r.data_desligamento,
        CAST(CASE WHEN r.data_desligamento IS NULL THEN 1 ELSE 0 END AS int) AS ativo_fim_mes,
        CAST(CASE WHEN r.data_desligamento IS NOT NULL THEN 1 ELSE 0 END AS int) AS desligado_no_mes,
        CAST(CASE WHEN YEAR(r.data_admissao) = YEAR(r.mes_ref)
                   AND MONTH(r.data_admissao) = MONTH(r.mes_ref) THEN 1 ELSE 0 END AS int) AS admitido_no_mes,
        r.horas_extras,
        r.faltas,
        CAST(r.nota_avaliacao AS decimal(3, 1))             AS nota_avaliacao
    FROM lh_aurora.silver.rh AS r
    LEFT JOIN gold.dim_filial AS f ON f.filial = r.filial;

    ------------------------------------------------------------------ fato_marketing (grão: campanha x dia)
    CREATE TABLE gold.fato_marketing AS
    SELECT
        CAST(CONVERT(char(8), m.data, 112) AS int)          AS data_key,
        c.campanha_key,
        CAST(m.regiao AS varchar(20))                       AS regiao,
        CAST(m.investimento AS decimal(18, 2))              AS investimento,
        m.impressoes,
        m.cliques,
        m.leads,
        m.conversoes
    FROM lh_aurora.silver.marketing AS m
    LEFT JOIN gold.dim_campanha AS c ON c.campanha_id = m.campanha_id;

    ------------------------------------------------------------------ registros do Logic App (04_sp_carregar_registros.sql)
    -- Só roda quando a Bronze já tem os dois registros (criados após o primeiro e-mail processado).
    IF (SELECT COUNT(*) FROM lh_aurora.INFORMATION_SCHEMA.TABLES
        WHERE TABLE_SCHEMA = 'bronze' AND TABLE_NAME IN ('log_emails', 'log_mensagens')) = 2
        EXEC gold.sp_carregar_registros;

    ------------------------------------------------------------------ insights da semana (06_sp_gerar_insights.sql)
    IF OBJECT_ID('gold.sp_gerar_insights') IS NOT NULL AND OBJECT_ID('gold.fato_recebimentos') IS NOT NULL
        EXEC gold.sp_gerar_insights;
END;
