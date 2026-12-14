CREATE TABLE [gold].[fato_entregas] (
    [entrega_id]        VARCHAR (30)    NULL,
    [pedido_id]         VARCHAR (20)    NULL,
    [data_envio_key]    INT             NULL,
    [data_prevista_key] INT             NULL,
    [data_entrega_key]  INT             NULL,
    [filial_key]        INT             NULL,
    [uf_destino]        VARCHAR (2)     NULL,
    [transportadora]    VARCHAR (50)    NULL,
    [status_entrega]    VARCHAR (30)    NULL,
    [peso_kg]           DECIMAL (18, 2) NULL,
    [custo_frete]       DECIMAL (18, 2) NULL,
    [dias_atraso]       INT             NULL,
    [no_prazo]          INT             NULL
);


GO