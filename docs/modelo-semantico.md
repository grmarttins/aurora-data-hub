# Modelo semântico `sm_aurora` (Direct Lake)

O modelo lê as tabelas `gold.*` do Warehouse `wh_aurora` em modo **Direct Lake**. Ele não importa nem copia os dados: o Power BI lê os arquivos Delta direto do OneLake, então o relatório fica atualizado assim que o pipeline termina.

> **Fonte da verdade:** o modelo é versionado em `fabric/sm_aurora.SemanticModel/` (TMDL). Os relacionamentos, a tabela de data, a ordenação, as colunas ocultas, os formatos e as medidas abaixo já estão aplicados nesses arquivos. Como o Git integration com GitHub está desativado no tenant, a sincronização é feita pela API REST do Fabric:
>
> ```bash
> az login                                   # conta do tenant do Fabric
> python scripts/fabric_modelo.py baixar     # Fabric -> fabric/sm_aurora.SemanticModel/
> python scripts/fabric_modelo.py enviar     # fabric/sm_aurora.SemanticModel/ -> Fabric
> ```
>
> Alterou o modelo no navegador? Rode `baixar` antes de editar os arquivos, para não sobrescrever a mudança. Este guia serve de referência do que o modelo contém.

## 1. Criar o modelo

1. Abra o `wh_aurora` e clique em **Relatórios** → **Novo modelo semântico**.
2. Dê o nome `sm_aurora` e marque as 11 tabelas do esquema `gold`.
3. Clique em **Confirmar**. O modelo abre no editor web.

## 2. Relacionamentos

Todos os relacionamentos são **muitos-para-um**, com filtro em **direção única** (dimensão → fato).

| Fato (muitos) | Coluna | Dimensão (um) | Ativo |
|---|---|---|---|
| fato_vendas | data_key | dim_data[data_key] | sim |
| fato_vendas | cliente_key | dim_cliente[cliente_key] | sim |
| fato_vendas | produto_key | dim_produto[produto_key] | sim |
| fato_vendas | filial_key | dim_filial[filial_key] | sim |
| fato_vendas | vendedor_key | dim_vendedor[vendedor_key] | sim |
| fato_entregas | data_envio_key | dim_data[data_key] | sim |
| fato_entregas | data_prevista_key | dim_data[data_key] | **não** |
| fato_entregas | data_entrega_key | dim_data[data_key] | **não** |
| fato_entregas | filial_key | dim_filial[filial_key] | sim |
| fato_financeiro | data_key | dim_data[data_key] | sim |
| fato_financeiro | filial_key | dim_filial[filial_key] | sim |
| fato_rh | data_key | dim_data[data_key] | sim |
| fato_rh | filial_key | dim_filial[filial_key] | sim |
| fato_marketing | data_key | dim_data[data_key] | sim |
| fato_marketing | campanha_key | dim_campanha[campanha_key] | sim |

As duas datas inativas de entregas são usadas com `USERELATIONSHIP` nas medidas.

## 3. Ajustes de modelagem

1. Marque a `dim_data` como tabela de data (**Marcar como tabela de data**, coluna `data`).
2. Configure a ordenação (**Classificar por coluna**):
   - `dim_data[nome_mes]` por `mes`;
   - `dim_data[dia_semana]` por `dia_semana_num`.
3. **Oculte** todas as colunas `*_key`, nas fatos e nas dimensões.
4. Defina o formato das colunas:
   - valores: moeda R$;
   - percentuais: `0,0%`.

## 4. Medidas (DAX)

Todas as medidas ficam na tabela `_Medidas` (tabela calculada sem dados, com uma coluna oculta), em pastas de exibição por setor. Elas cruzam as fatos pelas colunas totalmente qualificadas, então a tabela onde moram não altera o resultado.

### Vendas
```dax
Receita = CALCULATE ( SUM ( fato_vendas[valor_total] ), fato_vendas[status] = "Faturado" )

Pedidos = CALCULATE ( DISTINCTCOUNT ( fato_vendas[pedido_id] ), fato_vendas[status] = "Faturado" )

Ticket Médio = DIVIDE ( [Receita], [Pedidos] )

Itens Vendidos = CALCULATE ( SUM ( fato_vendas[quantidade] ), fato_vendas[status] = "Faturado" )

Taxa de Cancelamento =
DIVIDE (
    CALCULATE ( DISTINCTCOUNT ( fato_vendas[pedido_id] ), fato_vendas[status] = "Cancelado" ),
    DISTINCTCOUNT ( fato_vendas[pedido_id] )
)

Receita Mês Anterior = CALCULATE ( [Receita], DATEADD ( dim_data[data], -1, MONTH ) )

Receita MoM % = DIVIDE ( [Receita] - [Receita Mês Anterior], [Receita Mês Anterior] )

Receita Acumulada Ano = TOTALYTD ( [Receita], dim_data[data] )
```

### Logística
```dax
Entregas = COUNTROWS ( fato_entregas )

Entregas Concluídas = CALCULATE ( COUNTROWS ( fato_entregas ), NOT ISBLANK ( fato_entregas[data_entrega_key] ) )

Em Trânsito = CALCULATE ( COUNTROWS ( fato_entregas ), ISBLANK ( fato_entregas[data_entrega_key] ) )

% No Prazo = DIVIDE ( SUM ( fato_entregas[no_prazo] ), [Entregas Concluídas] )

Atraso Médio (dias) = CALCULATE ( AVERAGE ( fato_entregas[dias_atraso] ), fato_entregas[dias_atraso] > 0 )

Custo Frete = SUM ( fato_entregas[custo_frete] )

Frete % Receita = DIVIDE ( [Custo Frete], [Receita] )

Entregas por Data de Entrega =
CALCULATE ( [Entregas], USERELATIONSHIP ( fato_entregas[data_entrega_key], dim_data[data_key] ) )
```

### Financeiro
```dax
Receita Realizada = CALCULATE ( SUM ( fato_financeiro[valor_realizado] ), fato_financeiro[tipo] = "Receita" )

Despesa Realizada = CALCULATE ( SUM ( fato_financeiro[valor_realizado] ), fato_financeiro[tipo] = "Despesa" )

Despesa Orçada = CALCULATE ( SUM ( fato_financeiro[valor_orcado] ), fato_financeiro[tipo] = "Despesa" )

Resultado = [Receita Realizada] - [Despesa Realizada]

Margem % = DIVIDE ( [Resultado], [Receita Realizada] )

Desvio Orçamento Despesa % = DIVIDE ( [Despesa Realizada] - [Despesa Orçada], [Despesa Orçada] )

Valor em Atraso = CALCULATE ( SUM ( fato_financeiro[valor_realizado] ), fato_financeiro[status] = "Atrasado" )
```

### RH
`fato_rh` é um **snapshot mensal**: o mesmo funcionário aparece em todos os meses. Por isso headcount e folha **não podem ser somados entre meses**. As medidas usam sempre o último mês do período filtrado.

```dax
Headcount =
VAR UltimoMes = MAX ( fato_rh[data_key] )
RETURN CALCULATE ( SUM ( fato_rh[ativo_fim_mes] ), fato_rh[data_key] = UltimoMes )

Folha Mensal =
VAR UltimoMes = MAX ( fato_rh[data_key] )
RETURN CALCULATE ( SUM ( fato_rh[salario] ), fato_rh[data_key] = UltimoMes, fato_rh[ativo_fim_mes] = 1 )

Admissões = SUM ( fato_rh[admitido_no_mes] )

Desligamentos = SUM ( fato_rh[desligado_no_mes] )

Turnover % = DIVIDE ( [Desligamentos], AVERAGEX ( VALUES ( dim_data[ano_mes] ), [Headcount] ) )

Horas Extras = SUM ( fato_rh[horas_extras] )

Total de Faltas = SUM ( fato_rh[faltas] )

Nota Média Avaliação = AVERAGE ( fato_rh[nota_avaliacao] )
```

### Marketing
```dax
Investimento Total = SUM ( fato_marketing[investimento] )

Total de Leads = SUM ( fato_marketing[leads] )

Conversões = SUM ( fato_marketing[conversoes] )

CTR % = DIVIDE ( SUM ( fato_marketing[cliques] ), SUM ( fato_marketing[impressoes] ) )

CPL = DIVIDE ( [Investimento Total], [Total de Leads] )

Taxa de Conversão % = DIVIDE ( [Conversões], [Total de Leads] )

ROAS = DIVIDE ( [Receita], [Investimento Total] )
```

> O `ROAS` cruza duas fatos pela data (receita total ÷ investimento total no período). Ele serve como indicador geral, não como atribuição por campanha.
