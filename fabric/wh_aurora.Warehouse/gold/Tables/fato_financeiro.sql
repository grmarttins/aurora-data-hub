CREATE TABLE [gold].[fato_financeiro] (
    [data_key]        INT             NULL,
    [filial_key]      INT             NULL,
    [tipo]            VARCHAR (20)    NULL,
    [centro_custo]    VARCHAR (30)    NULL,
    [categoria]       VARCHAR (50)    NULL,
    [forma_pagamento] VARCHAR (30)    NULL,
    [status]          VARCHAR (20)    NULL,
    [valor_orcado]    DECIMAL (18, 2) NULL,
    [valor_realizado] DECIMAL (18, 2) NULL
);


GO