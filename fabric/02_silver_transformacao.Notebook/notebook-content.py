# Fabric notebook source

# METADATA ********************

# META {
# META   "kernel_info": {
# META     "name": "synapse_pyspark"
# META   },
# META   "dependencies": {
# META     "lakehouse": {
# META       "default_lakehouse": "e3d1f9df-528e-46fc-915e-70dec47122fc",
# META       "default_lakehouse_name": "lh_aurora",
# META       "default_lakehouse_workspace_id": "17f06a86-071e-43dd-90d2-fa794568a702",
# META       "known_lakehouses": [
# META         {
# META           "id": "e3d1f9df-528e-46fc-915e-70dec47122fc"
# META         }
# META       ]
# META     }
# META   }
# META }

# MARKDOWN ********************

# # 02 · Silver: limpeza e tipagem
# 
# Lê as tabelas `bronze.<setor>` e grava tabelas limpas e tipadas em `silver.<setor>`.
# 
# **O que a Silver resolve** (sujeira que veio nas planilhas):
# 
# | Problema na Bronze | Tratamento |
# |---|---|
# | Tudo como texto | Datas viram `date`, valores `decimal(18,2)`, contagens `int` |
# | Datas de vendas como `dd/mm/aaaa` em mar/jun/set | Leitura dos dois formatos |
# | Clientes com espaços e em MAIÚSCULAS | `trim` + grafia mais frequente do mesmo cliente |
# | Linhas duplicadas (~1%) | Remoção pela chave de negócio |
# | Logística de abr/jul com `Frete (R$)` | `frete_r` unificada em `custo_frete` |
# | Planilha reenviada para o mesmo mês | Vale só o arquivo carregado por último |
# 
# **Estratégia de carga:** reconstrução completa (`overwrite`) a cada execução. Com esse volume é rápido, e o resultado é sempre o mesmo, não importa quantas vezes o notebook rode (idempotente).
# 
# Cada execução grava um resumo em `silver.log_qualidade`.
# 
# **Pré-requisito:** `lh_aurora` anexado como lakehouse padrão.


# CELL ********************

# Parâmetros
ORIGEM = "bronze"
DESTINO = "silver"

# METADATA ********************

# META {
# META   "language": "python",
# META   "language_group": "synapse_pyspark"
# META }

# CELL ********************

from datetime import datetime, timezone
from pyspark.sql import DataFrame, Window
from pyspark.sql import functions as F

spark.sql(f"CREATE SCHEMA IF NOT EXISTS {DESTINO}")
data_execucao = datetime.now(timezone.utc).replace(tzinfo=None)
qualidade = []


def ler_bronze(setor: str) -> DataFrame:
    """Lê a Bronze mantendo, por mês, só o arquivo carregado por último (reenvio substitui)."""
    df = spark.table(f"{ORIGEM}.{setor}")
    ultimo = Window.partitionBy("_mes_referencia")
    return (
        df.withColumn("_ultima_carga", F.max("_data_carga").over(ultimo))
        .filter(F.col("_data_carga") == F.col("_ultima_carga"))
        .drop("_ultima_carga")
    )


def coluna(df: DataFrame, nome: str):
    """Coluna se existir; senão nulo. Protege contra desvio de esquema."""
    return F.col(nome) if nome in df.columns else F.lit(None).cast("string")


def texto(c):
    """Remove espaços nas pontas; texto vazio vira nulo."""
    limpo = F.trim(c)
    return F.when(limpo == "", None).otherwise(limpo)


def data(c):
    """Aceita '2026-03-15 00:00:00', '2026-03-15' e '15/03/2026'."""
    c = F.trim(c)
    return (
        F.when(c.rlike(r"^\d{2}/\d{2}/\d{4}$"), F.to_date(c, "dd/MM/yyyy"))
        .when(c.rlike(r"^\d{4}-\d{2}-\d{2}"), F.to_date(F.substring(c, 1, 10), "yyyy-MM-dd"))
    )


def valor(c):
    return F.trim(c).cast("double").cast("decimal(18,2)")


def inteiro(c):
    return F.trim(c).cast("double").cast("int")


def gravar(df: DataFrame, setor: str, linhas_bronze: int, chave: list):
    """Remove duplicados pela chave, grava a Silver e registra a qualidade."""
    sem_dup = df.dropDuplicates(chave)
    sem_dup = sem_dup.withColumn("_data_silver", F.lit(data_execucao).cast("timestamp"))
    (
        sem_dup.write.format("delta").mode("overwrite")
        .option("overwriteSchema", "true")
        .saveAsTable(f"{DESTINO}.{setor}")
    )
    linhas = sem_dup.count()
    qualidade.append((setor, linhas_bronze, linhas_bronze - linhas, linhas))
    print(f"{setor}: {linhas_bronze} -> {linhas} linhas ({linhas_bronze - linhas} duplicadas removidas)")

# METADATA ********************

# META {
# META   "language": "python",
# META   "language_group": "synapse_pyspark"
# META }

# MARKDOWN ********************

# ## Vendas

# CELL ********************

if spark.catalog.tableExists(f"{ORIGEM}.vendas"):
    b = ler_bronze("vendas")

    # Grafia oficial do cliente = forma mais frequente entre as variações do mesmo nome
    b = b.withColumn("_cliente_limpo", texto(F.col("cliente")))
    b = b.withColumn("_cliente_chave", F.upper(F.col("_cliente_limpo")))
    contagem = b.groupBy("_cliente_chave", "_cliente_limpo").count()
    rank = Window.partitionBy("_cliente_chave").orderBy(F.desc("count"), F.col("_cliente_limpo"))
    grafia = (
        contagem.withColumn("_n", F.row_number().over(rank))
        .filter("_n = 1")
        .select("_cliente_chave", F.col("_cliente_limpo").alias("cliente_oficial"))
    )

    vendas = (
        b.join(grafia, "_cliente_chave", "left")
        .select(
            texto(F.col("pedido_id")).alias("pedido_id"),
            data(F.col("data_pedido")).alias("data_pedido"),
            F.col("cliente_oficial").alias("cliente"),
            texto(F.col("vendedor")).alias("vendedor"),
            texto(F.col("filial")).alias("filial"),
            texto(F.col("canal")).alias("canal"),
            texto(F.col("produto")).alias("produto"),
            texto(F.col("categoria")).alias("categoria"),
            inteiro(F.col("quantidade")).alias("quantidade"),
            valor(F.col("preco_unitario")).alias("preco_unitario"),
            valor(F.col("desconto_pct")).alias("desconto_pct"),
            valor(F.col("valor_total")).alias("valor_total"),
            texto(F.col("status")).alias("status"),
            F.col("_arquivo_origem"),
            F.col("_mes_referencia"),
        )
    )
    gravar(vendas, "vendas", b.count(), ["pedido_id", "produto"])
else:
    print("vendas: Bronze ainda vazia")

# METADATA ********************

# META {
# META   "language": "python",
# META   "language_group": "synapse_pyspark"
# META }

# MARKDOWN ********************

# ## Logística

# CELL ********************

if spark.catalog.tableExists(f"{ORIGEM}.logistica"):
    b = ler_bronze("logistica")
    logistica = b.select(
        texto(F.col("entrega_id")).alias("entrega_id"),
        texto(F.col("pedido_id")).alias("pedido_id"),
        texto(F.col("filial_origem")).alias("filial_origem"),
        texto(F.col("uf_destino")).alias("uf_destino"),
        texto(F.col("transportadora")).alias("transportadora"),
        data(F.col("data_envio")).alias("data_envio"),
        data(F.col("data_prevista")).alias("data_prevista"),
        data(F.col("data_entrega")).alias("data_entrega"),
        valor(F.col("peso_kg")).alias("peso_kg"),
        # abr/jul chegaram com 'Frete (R$)' -> 'frete_r' na Bronze
        F.coalesce(valor(coluna(b, "custo_frete")), valor(coluna(b, "frete_r"))).alias("custo_frete"),
        texto(F.col("status_entrega")).alias("status_entrega"),
        F.col("_arquivo_origem"),
        F.col("_mes_referencia"),
    ).withColumn(
        "dias_atraso",
        F.greatest(F.lit(0), F.datediff("data_entrega", "data_prevista")),
    )
    gravar(logistica, "logistica", b.count(), ["entrega_id"])
else:
    print("logistica: Bronze ainda vazia")

# METADATA ********************

# META {
# META   "language": "python",
# META   "language_group": "synapse_pyspark"
# META }

# MARKDOWN ********************

# ## Financeiro

# CELL ********************

if spark.catalog.tableExists(f"{ORIGEM}.financeiro"):
    b = ler_bronze("financeiro")
    financeiro = b.select(
        data(F.col("data_vencimento")).alias("data_vencimento"),
        texto(F.col("tipo")).alias("tipo"),
        texto(F.col("centro_custo")).alias("centro_custo"),
        texto(F.col("categoria")).alias("categoria"),
        texto(F.col("filial")).alias("filial"),
        texto(F.col("forma_pagamento")).alias("forma_pagamento"),
        valor(F.col("valor_orcado")).alias("valor_orcado"),
        valor(F.col("valor_realizado")).alias("valor_realizado"),
        texto(F.col("status")).alias("status"),
        F.col("_arquivo_origem"),
        F.col("_mes_referencia"),
    )
    # Sem chave natural: duplicado = linha idêntica em todas as colunas de negócio
    chave = [c for c in financeiro.columns if not c.startswith("_")]
    gravar(financeiro, "financeiro", b.count(), chave)
else:
    print("financeiro: Bronze ainda vazia")

# METADATA ********************

# META {
# META   "language": "python",
# META   "language_group": "synapse_pyspark"
# META }

# MARKDOWN ********************

# ## RH

# CELL ********************

if spark.catalog.tableExists(f"{ORIGEM}.rh"):
    b = ler_bronze("rh")
    rh = b.select(
        F.to_date(F.concat(F.trim(F.col("mes_ref")), F.lit("-01"))).alias("mes_ref"),
        texto(F.col("matricula")).alias("matricula"),
        texto(F.col("nome")).alias("nome"),
        texto(F.col("cargo")).alias("cargo"),
        texto(F.col("departamento")).alias("departamento"),
        texto(F.col("filial")).alias("filial"),
        valor(F.col("salario")).alias("salario"),
        data(F.col("data_admissao")).alias("data_admissao"),
        data(F.col("data_desligamento")).alias("data_desligamento"),
        inteiro(F.col("horas_extras")).alias("horas_extras"),
        inteiro(F.col("faltas")).alias("faltas"),
        F.trim(F.col("nota_avaliacao")).cast("decimal(3,1)").alias("nota_avaliacao"),
        F.col("_arquivo_origem"),
        F.col("_mes_referencia"),
    )
    gravar(rh, "rh", b.count(), ["mes_ref", "matricula"])
else:
    print("rh: Bronze ainda vazia")

# METADATA ********************

# META {
# META   "language": "python",
# META   "language_group": "synapse_pyspark"
# META }

# MARKDOWN ********************

# ## Marketing

# CELL ********************

if spark.catalog.tableExists(f"{ORIGEM}.marketing"):
    b = ler_bronze("marketing")
    marketing = b.select(
        texto(F.col("campanha_id")).alias("campanha_id"),
        texto(F.col("campanha")).alias("campanha"),
        texto(F.col("canal")).alias("canal"),
        data(F.col("data")).alias("data"),
        texto(F.col("regiao")).alias("regiao"),
        valor(F.col("investimento")).alias("investimento"),
        inteiro(F.col("impressoes")).alias("impressoes"),
        inteiro(F.col("cliques")).alias("cliques"),
        inteiro(F.col("leads")).alias("leads"),  # nulos mantidos: não inventamos leads
        inteiro(F.col("conversoes")).alias("conversoes"),
        F.col("_arquivo_origem"),
        F.col("_mes_referencia"),
    )
    gravar(marketing, "marketing", b.count(), ["campanha_id", "data"])
else:
    print("marketing: Bronze ainda vazia")

# METADATA ********************

# META {
# META   "language": "python",
# META   "language_group": "synapse_pyspark"
# META }

# MARKDOWN ********************

# ## Registro de qualidade

# CELL ********************

if qualidade:
    log = (
        spark.createDataFrame(qualidade, "tabela string, linhas_bronze long, duplicadas_removidas long, linhas_silver long")
        .withColumn("data_execucao", F.lit(data_execucao).cast("timestamp"))
    )
    log.write.format("delta").mode("append").saveAsTable(f"{DESTINO}.log_qualidade")
    display(log)
else:
    print("Nenhuma tabela Bronze encontrada.")

# METADATA ********************

# META {
# META   "language": "python",
# META   "language_group": "synapse_pyspark"
# META }

# MARKDOWN ********************

# ## Conferências

# CELL ********************

# Nenhuma data pode ter ficado nula por falha de conversão
checagens = {
    "vendas": "data_pedido",
    "logistica": "data_envio",
    "financeiro": "data_vencimento",
    "marketing": "data",
}
for setor, col in checagens.items():
    if spark.catalog.tableExists(f"{DESTINO}.{setor}"):
        nulas = spark.table(f"{DESTINO}.{setor}").filter(F.col(col).isNull()).count()
        print(f"{setor}.{col}: {nulas} data(s) nula(s)", "✅" if nulas == 0 else "⚠️")

if spark.catalog.tableExists(f"{DESTINO}.logistica"):
    nulos = spark.table(f"{DESTINO}.logistica").filter("custo_frete IS NULL").count()
    print(f"logistica.custo_frete: {nulos} nulo(s)", "✅" if nulos == 0 else "⚠️")

# METADATA ********************

# META {
# META   "language": "python",
# META   "language_group": "synapse_pyspark"
# META }
