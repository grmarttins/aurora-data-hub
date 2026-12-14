CREATE TABLE [gold].[fato_vendas] (
    [pedido_id]      VARCHAR (20)    NULL,
    [data_key]       INT             NULL,
    [cliente_key]    INT             NULL,
    [produto_key]    INT             NULL,
    [filial_key]     INT             NULL,
    [vendedor_key]   INT             NULL,
    [canal]          VARCHAR (30)    NULL,
    [status]         VARCHAR (20)    NULL,
    [quantidade]     INT             NULL,
    [preco_unitario] DECIMAL (18, 2) NULL,
    [desconto_pct]   DECIMAL (18, 2) NULL,
    [valor_total]    DECIMAL (18, 2) NULL
);


GO