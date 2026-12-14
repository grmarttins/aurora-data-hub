-- Conferência da Gold: linhas por tabela e chaves órfãs (deveriam ser 0)
SELECT 'fato_vendas' AS tabela, COUNT(*) AS linhas FROM gold.fato_vendas
UNION ALL SELECT 'fato_entregas',   COUNT(*) FROM gold.fato_entregas
UNION ALL SELECT 'fato_financeiro', COUNT(*) FROM gold.fato_financeiro
UNION ALL SELECT 'fato_rh',         COUNT(*) FROM gold.fato_rh
UNION ALL SELECT 'fato_marketing',  COUNT(*) FROM gold.fato_marketing
UNION ALL SELECT 'dim_cliente',     COUNT(*) FROM gold.dim_cliente
UNION ALL SELECT 'dim_produto',     COUNT(*) FROM gold.dim_produto
UNION ALL SELECT 'dim_filial',      COUNT(*) FROM gold.dim_filial
UNION ALL SELECT 'dim_vendedor',    COUNT(*) FROM gold.dim_vendedor
UNION ALL SELECT 'dim_campanha',    COUNT(*) FROM gold.dim_campanha
UNION ALL SELECT 'dim_data',        COUNT(*) FROM gold.dim_data;

SELECT
    SUM(CASE WHEN v.cliente_key IS NULL THEN 1 ELSE 0 END) AS vendas_sem_cliente,
    SUM(CASE WHEN v.produto_key IS NULL THEN 1 ELSE 0 END) AS vendas_sem_produto,
    SUM(CASE WHEN v.filial_key  IS NULL THEN 1 ELSE 0 END) AS vendas_sem_filial,
    SUM(CASE WHEN d.data_key    IS NULL THEN 1 ELSE 0 END) AS vendas_sem_data
FROM gold.fato_vendas AS v
LEFT JOIN gold.dim_data AS d ON d.data_key = v.data_key;

-- Receita faturada por mês (sanidade: novembro deve ser o maior, Black Friday)
SELECT d.ano_mes, SUM(v.valor_total) AS receita
FROM gold.fato_vendas AS v
JOIN gold.dim_data AS d ON d.data_key = v.data_key
WHERE v.status = 'Faturado'
GROUP BY d.ano_mes
ORDER BY d.ano_mes;
