CREATE TABLE [gold].[dim_data] (
    [data_key]       INT          NULL,
    [data]           DATE         NULL,
    [ano]            INT          NULL,
    [trimestre]      INT          NULL,
    [mes]            INT          NULL,
    [nome_mes]       VARCHAR (10) NULL,
    [ano_mes]        VARCHAR (7)  NULL,
    [dia]            INT          NULL,
    [dia_semana_num] INT          NULL,
    [dia_semana]     VARCHAR (10) NULL,
    [dia_util]       BIT          NULL
);


GO