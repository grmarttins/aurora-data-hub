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

# # 01 · Bronze: ingestão das planilhas
# 
# Lê os `.xlsx` de `Files/entrada-email/<setor>/` (atalho para o Data Lake Gen2, abastecido pelo Logic App a partir dos e-mails) e grava uma tabela Delta por setor em `bronze.<setor>`.
# 
# **Regras da camada Bronze**
# - Os dados ficam **como chegaram**: todas as colunas como texto, sem limpeza (isso é papel da Silver).
# - Só os nomes das colunas são padronizados (minúsculas, sem acento, `_` no lugar de espaços), porque o Delta não aceita caracteres como `(`, `)` e espaço.
# - Cada linha ganha colunas de controle: `_arquivo_origem`, `_mes_referencia`, `_linha_origem` e `_data_carga`.
# - A carga é **incremental**: arquivo já carregado não é lido de novo.
# - Arquivos vazios ou ilegíveis vão para `Files/entrada-email/_quarentena/`.
# - Cada execução registra o resultado em `bronze.log_cargas`.
# 
# **Pré-requisito:** o Lakehouse `lh_aurora` precisa estar anexado como *lakehouse padrão* do notebook.

# CELL ********************

# Parâmetros
SETORES = ["vendas", "financeiro", "rh", "logistica", "marketing"]
RAIZ_ENTRADA = "/lakehouse/default/Files/entrada-email"   # atalho OneLake -> Data Lake Gen2
ESQUEMA = "bronze"
REPROCESSAR = False        # True = apaga e recarrega tudo (ignora o histórico)
MOVER_INVALIDOS = True     # move arquivos vazios ou ilegíveis para a quarentena

# METADATA ********************

# META {
# META   "language": "python",
# META   "language_group": "synapse_pyspark"
# META }

# CELL ********************

import re
import shutil
import unicodedata
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

COLUNAS_CONTROLE = ["_arquivo_origem", "_mes_referencia", "_linha_origem"]


def normalizar_coluna(nome) -> str:
    """'Frete (R$)' -> 'frete_r' | 'Data Pedido' -> 'data_pedido'"""
    texto = unicodedata.normalize("NFKD", str(nome)).encode("ascii", "ignore").decode()
    texto = re.sub(r"[^0-9a-zA-Z]+", "_", texto).strip("_").lower()
    return texto or "coluna_sem_nome"


def nomes_unicos(colunas):
    """Evita colunas repetidas depois da normalização (ex.: 'Valor' e 'valor')."""
    vistos, saida = {}, []
    for c in colunas:
        vistos[c] = vistos.get(c, 0) + 1
        saida.append(c if vistos[c] == 1 else f"{c}_{vistos[c]}")
    return saida


def mes_do_arquivo(nome: str):
    achado = re.search(r"_(\d{4}-\d{2})", nome)
    return achado.group(1) if achado else None


def ler_excel(caminho: Path) -> pd.DataFrame:
    """Lê a primeira aba como texto e acrescenta as colunas de controle."""
    df = pd.read_excel(caminho, dtype=str, engine="openpyxl")
    df.columns = nomes_unicos([normalizar_coluna(c) for c in df.columns])
    df["_arquivo_origem"] = caminho.name
    df["_mes_referencia"] = mes_do_arquivo(caminho.name)
    df["_linha_origem"] = (df.index + 2).astype(str)  # linha 1 do Excel é o cabeçalho
    return df

# METADATA ********************

# META {
# META   "language": "python",
# META   "language_group": "synapse_pyspark"
# META }

# CELL ********************

from pyspark.sql import functions as F
from pyspark.sql import types as T

spark.sql(f"CREATE SCHEMA IF NOT EXISTS {ESQUEMA}")


def arquivos_carregados(tabela: str) -> set:
    if REPROCESSAR or not spark.catalog.tableExists(tabela):
        return set()
    linhas = spark.table(tabela).select("_arquivo_origem").distinct().collect()
    return {linha[0] for linha in linhas}


def para_spark(pdf: pd.DataFrame, data_carga):
    pdf = pdf.astype(object).where(pdf.notna(), None)  # NaN -> null
    esquema = T.StructType([T.StructField(c, T.StringType(), True) for c in pdf.columns])
    return (
        spark.createDataFrame(pdf, schema=esquema)
        .withColumn("_linha_origem", F.col("_linha_origem").cast("int"))
        .withColumn("_data_carga", F.lit(data_carga).cast("timestamp"))
    )


def mover_para_quarentena(caminho: Path):
    destino = Path(RAIZ_ENTRADA) / "_quarentena" / caminho.name
    destino.parent.mkdir(parents=True, exist_ok=True)
    shutil.move(str(caminho), str(destino))

# METADATA ********************

# META {
# META   "language": "python",
# META   "language_group": "synapse_pyspark"
# META }

# CELL ********************

data_carga = datetime.now(timezone.utc).replace(tzinfo=None)
log = []

for setor in SETORES:
    tabela = f"{ESQUEMA}.{setor}"
    pasta = Path(RAIZ_ENTRADA) / setor
    ja_carregados = arquivos_carregados(tabela)
    novos = [a for a in sorted(pasta.glob("*.xlsx")) if a.name not in ja_carregados]

    lidos = []
    for arquivo in novos:
        try:
            df = ler_excel(arquivo)
            if df.empty:
                raise ValueError("arquivo sem linhas")
            lidos.append(df)
            log.append((setor, arquivo.name, len(df), "carregado", None))
        except Exception as erro:
            log.append((setor, arquivo.name, 0, "quarentena", str(erro)[:500]))
            if MOVER_INVALIDOS:
                mover_para_quarentena(arquivo)

    if not lidos:
        print(f"{setor}: nada novo")
        continue

    # concat une pelo nome da coluna; coluna que falta em um arquivo vira null
    sdf = para_spark(pd.concat(lidos, ignore_index=True), data_carga)
    (
        sdf.write.format("delta")
        .mode("overwrite" if REPROCESSAR else "append")
        .option("mergeSchema", "true")                       # aceita colunas novas
        .option("overwriteSchema", "true" if REPROCESSAR else "false")
        .saveAsTable(tabela)
    )
    print(f"{setor}: {len(lidos)} arquivo(s), {sdf.count()} linha(s) -> {tabela}")

# METADATA ********************

# META {
# META   "language": "python",
# META   "language_group": "synapse_pyspark"
# META }

# CELL ********************

# Registro da execução
esquema_log = T.StructType([
    T.StructField("setor", T.StringType()),
    T.StructField("arquivo", T.StringType()),
    T.StructField("linhas", T.LongType()),
    T.StructField("status", T.StringType()),
    T.StructField("mensagem", T.StringType()),
])
if log:
    (
        spark.createDataFrame(log, esquema_log)
        .withColumn("data_carga", F.lit(data_carga).cast("timestamp"))
        .write.format("delta").mode("append").saveAsTable(f"{ESQUEMA}.log_cargas")
    )
display(spark.createDataFrame(log, esquema_log)) if log else print("Nenhum arquivo novo.")

# METADATA ********************

# META {
# META   "language": "python",
# META   "language_group": "synapse_pyspark"
# META }

# MARKDOWN ********************

# ## Conferência

# CELL ********************

resumo = [
    (setor, *spark.sql(f"SELECT COUNT(*), COUNT(DISTINCT _arquivo_origem) FROM {ESQUEMA}.{setor}").first())
    for setor in SETORES
    if spark.catalog.tableExists(f"{ESQUEMA}.{setor}")
]
display(spark.createDataFrame(resumo, "tabela string, linhas long, arquivos long")) if resumo else print("Nenhuma tabela Bronze ainda.")

# METADATA ********************

# META {
# META   "language": "python",
# META   "language_group": "synapse_pyspark"
# META }

# CELL ********************

# Desvio de esquema que a Silver vai tratar: em abr e jul a coluna de frete veio com outro nome
if not spark.catalog.tableExists(f"{ESQUEMA}.logistica"):
    raise SystemExit("bronze.logistica ainda não existe: nenhum arquivo de logística foi carregado.")
logistica = spark.table(f"{ESQUEMA}.logistica")
colunas_frete = [c for c in ["custo_frete", "frete_r"] if c in logistica.columns]
if "frete_r" not in colunas_frete:
    print("Aviso: coluna 'frete_r' ausente. Os arquivos de abr/jul de logística foram carregados?")
display(
    logistica.groupBy("_mes_referencia")
    .agg(*[F.count(c).alias(c) for c in colunas_frete])
    .orderBy("_mes_referencia")
)

# METADATA ********************

# META {
# META   "language": "python",
# META   "language_group": "synapse_pyspark"
# META }
