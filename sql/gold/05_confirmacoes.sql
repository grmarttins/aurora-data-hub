-- Gold · Confirmações de recebimento feitas pela gerência no painel
-- Gravada pela User Data Function fn_confirmar_recebimento (item udf_aurora), uma linha por confirmação.
-- NÃO é recriada pelas procedures de carga: é a única tabela da Gold escrita pelo painel.
-- Horários em Brasília (UTC-3).
-- Uso: rodar uma vez no wh_aurora (idempotente).

IF OBJECT_ID('gold.confirmacoes') IS NULL
CREATE TABLE gold.confirmacoes (
    confirmacao_id   varchar(36)   NOT NULL,   -- = pedido_id do JSON gravado em _saida
    recebimento_id   varchar(60)   NOT NULL,   -- -> gold.fato_recebimentos.recebimento_id
    setor            varchar(20)   NULL,
    competencia      varchar(7)    NULL,       -- AAAA-MM
    confirmado_em    datetime2(0)  NULL,
    confirmado_por   varchar(200)  NULL,       -- usuário do Fabric que clicou no botão
    mensagem         varchar(4000) NULL,       -- texto enviado ao setor
    mensagem_editada bit           NULL,       -- 1 = a gerência alterou o rascunho
    status           varchar(20)   NULL        -- 'na_fila' (pedido gravado para o la-aurora-envio)
);
