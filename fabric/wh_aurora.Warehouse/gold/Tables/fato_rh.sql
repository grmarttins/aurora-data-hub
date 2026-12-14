CREATE TABLE [gold].[fato_rh] (
    [data_key]          INT             NULL,
    [filial_key]        INT             NULL,
    [matricula]         VARCHAR (10)    NULL,
    [nome]              VARCHAR (100)   NULL,
    [cargo]             VARCHAR (50)    NULL,
    [departamento]      VARCHAR (30)    NULL,
    [salario]           DECIMAL (18, 2) NULL,
    [data_admissao]     DATE            NULL,
    [data_desligamento] DATE            NULL,
    [ativo_fim_mes]     INT             NULL,
    [desligado_no_mes]  INT             NULL,
    [admitido_no_mes]   INT             NULL,
    [horas_extras]      INT             NULL,
    [faltas]            INT             NULL,
    [nota_avaliacao]    DECIMAL (3, 1)  NULL
);


GO