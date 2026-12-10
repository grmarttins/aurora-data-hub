"""Gera planilhas .xlsx fictícias de 5 setores da 'Distribuidora Aurora'.

Uso:  python scripts/gerar_dados.py
Saída: data/raw/<setor>/<setor>_AAAA-MM.xlsx  (+ data/raw/_arquivos_invalidos/)
Seed fixa => resultado reproduzível.
"""
import random
import zlib
from datetime import date, timedelta
from pathlib import Path

import numpy as np
import pandas as pd
from faker import Faker

SEED = 42
random.seed(SEED)
np.random.seed(SEED)
fake = Faker("pt_BR")
Faker.seed(SEED)

RAIZ = Path(__file__).resolve().parent.parent / "data" / "raw"
MESES = [(2026, m) for m in range(1, 12)]  # jan..nov/2026

# ---------------------------------------------------------------- dimensões
FILIAIS = {
    "SP-Capital": "SP", "RJ-Centro": "RJ", "MG-BH": "MG",
    "PR-Curitiba": "PR", "BA-Salvador": "BA", "PE-Recife": "PE",
}
UFS_DESTINO = ["SP", "RJ", "MG", "PR", "SC", "RS", "BA", "PE", "CE", "GO", "DF", "ES"]
CATEGORIAS = {
    "Bebidas": (4, 40), "Mercearia": (3, 60), "Limpeza": (5, 35),
    "Higiene": (4, 45), "Congelados": (8, 70), "Hortifruti": (2, 25),
}
PRODUTOS = []
for cat, (pmin, pmax) in CATEGORIAS.items():
    for i in range(1, 11):
        PRODUTOS.append({
            "produto": f"{cat} Item {i:02d}", "categoria": cat,
            "preco": round(random.uniform(pmin, pmax), 2),
        })
CLIENTES = [fake.company() for _ in range(180)]
VENDEDORES = [fake.name() for _ in range(14)]
CANAIS = ["Loja", "Televendas", "E-commerce", "Representante"]
CARRIERS = ["TransRápido", "LogiBrasil", "EntregaJá", "Rodonaves Sul"]
CARGOS = {
    "Vendas": ["Vendedor", "Supervisor de Vendas", "Gerente Comercial"],
    "Logística": ["Motorista", "Auxiliar de Estoque", "Analista de Logística"],
    "Financeiro": ["Analista Financeiro", "Assistente Fiscal"],
    "Marketing": ["Analista de Marketing", "Designer"],
    "RH": ["Analista de RH", "Assistente de DP"],
}
SAL_BASE = {"Vendedor": 2800, "Supervisor de Vendas": 5500, "Gerente Comercial": 11000,
            "Motorista": 3200, "Auxiliar de Estoque": 2300, "Analista de Logística": 5200,
            "Analista Financeiro": 5800, "Assistente Fiscal": 3500,
            "Analista de Marketing": 5000, "Designer": 4300,
            "Analista de RH": 4800, "Assistente de DP": 3000}
CENTROS = {
    "Operacional": ["Aluguel", "Energia", "Manutenção", "Combustível"],
    "Pessoal": ["Folha", "Benefícios", "Treinamento"],
    "Comercial": ["Comissões", "Viagens", "Marketing"],
    "Receita": ["Venda de Mercadorias", "Serviços", "Receitas Financeiras"],
}
CAMPANHAS = [
    ("Black Friday", "Google Ads"), ("Volta às Aulas", "Meta Ads"),
    ("Dia das Mães", "E-mail"), ("Páscoa", "Meta Ads"),
    ("Festival de Verão", "Google Ads"), ("Clube Aurora", "E-mail"),
    ("Aniversário Aurora", "Influenciadores"), ("Inverno Quente", "TikTok Ads"),
]


# ---------------------------------------------------------------- utilitários
def sazonalidade(mes: int) -> float:
    return {1: 0.9, 2: 0.85, 3: 0.95, 4: 1.0, 5: 1.1, 6: 1.0,
            7: 0.95, 8: 1.0, 9: 1.05, 10: 1.1, 11: 1.35}[mes]


def dias_do_mes(ano: int, mes: int):
    d = date(ano, mes, 1)
    while d.month == mes:
        yield d
        d += timedelta(days=1)


def sujar(df: pd.DataFrame, col_texto: str | None = None, pct_nulo=0.01, pct_dup=0.01):
    """Injeta duplicatas, nulos e espaços sobrando (sujeira realista)."""
    df = df.copy()
    n = len(df)
    dup = df.sample(max(1, int(n * pct_dup)), random_state=random.randint(0, 9999))
    df = pd.concat([df, dup], ignore_index=True)
    if col_texto:
        idx = df.sample(frac=0.03, random_state=random.randint(0, 9999)).index
        df.loc[idx, col_texto] = df.loc[idx, col_texto].astype(str).apply(lambda s: f"  {s.upper()} ")
    return df


def salvar(df: pd.DataFrame, setor: str, ano: int, mes: int, aba="Dados"):
    pasta = RAIZ / setor
    pasta.mkdir(parents=True, exist_ok=True)
    caminho = pasta / f"{setor}_{ano}-{mes:02d}.xlsx"
    with pd.ExcelWriter(caminho, engine="openpyxl") as xw:
        df.to_excel(xw, sheet_name=aba, index=False)
    return caminho


# ---------------------------------------------------------------- geradores
def gerar_vendas(ano, mes, contador):
    linhas = []
    n_pedidos = int(random.randint(330, 420) * sazonalidade(mes))
    for _ in range(n_pedidos):
        contador[0] += 1
        pid = f"PED-{contador[0]:06d}"
        dia = random.choice(list(dias_do_mes(ano, mes)))
        cliente = random.choice(CLIENTES)
        vend = random.choice(VENDEDORES)
        filial = random.choice(list(FILIAIS))
        canal = random.choices(CANAIS, weights=[40, 20, 25, 15])[0]
        status = random.choices(["Faturado", "Cancelado", "Devolvido"], weights=[92, 5, 3])[0]
        for prod in random.sample(PRODUTOS, random.randint(1, 4)):
            qtd = random.randint(1, 40)
            desc = random.choice([0, 0, 0, 2, 5, 8, 10, 15])
            linhas.append({
                "pedido_id": pid, "data_pedido": dia, "cliente": cliente,
                "vendedor": vend, "filial": filial, "canal": canal,
                "produto": prod["produto"], "categoria": prod["categoria"],
                "quantidade": qtd, "preco_unitario": prod["preco"],
                "desconto_pct": desc, "status": status,
            })
    df = pd.DataFrame(linhas)
    df["valor_total"] = (df.quantidade * df.preco_unitario * (1 - df.desconto_pct / 100)).round(2)
    return df


def gerar_logistica(vendas_mes: pd.DataFrame, ano, mes):
    base = vendas_mes[vendas_mes.status == "Faturado"].drop_duplicates("pedido_id")
    linhas = []
    for i, r in enumerate(base.itertuples(), start=1):
        envio = r.data_pedido + timedelta(days=random.randint(0, 2))
        prazo = random.randint(2, 8)
        atraso = random.choices([0, 0, 0, 1, 2, 4, 7], weights=[55, 10, 10, 10, 8, 5, 2])[0]
        entrega = envio + timedelta(days=prazo + atraso)
        em_transito = entrega > date(2026, 12, 9)
        linhas.append({
            "entrega_id": f"ENT-{ano}{mes:02d}-{i:05d}", "pedido_id": r.pedido_id,
            "filial_origem": r.filial, "uf_destino": random.choice(UFS_DESTINO),
            "transportadora": random.choice(CARRIERS),
            "data_envio": envio, "data_prevista": envio + timedelta(days=prazo),
            "data_entrega": None if em_transito else entrega,
            "peso_kg": round(random.uniform(5, 900), 1),
            "custo_frete": round(random.uniform(35, 1400), 2),
            "status_entrega": "Em trânsito" if em_transito else (
                "Entregue com atraso" if atraso else "Entregue"),
        })
    return pd.DataFrame(linhas)


def gerar_financeiro(ano, mes, receita_vendas):
    linhas = []
    for centro, cats in CENTROS.items():
        for filial in FILIAIS:
            for cat in cats:
                tipo = "Receita" if centro == "Receita" else "Despesa"
                base = receita_vendas / len(FILIAIS) / 3 if tipo == "Receita" else random.uniform(8e3, 6e4)
                for _ in range(random.randint(2, 5)):
                    orcado = round(base * random.uniform(0.9, 1.1) / 3, 2)
                    real = round(orcado * random.uniform(0.8, 1.25), 2)
                    venc = random.choice(list(dias_do_mes(ano, mes)))
                    status = random.choices(["Pago", "Pendente", "Atrasado"], weights=[75, 15, 10])[0]
                    linhas.append({
                        "data_vencimento": venc, "tipo": tipo, "centro_custo": centro,
                        "categoria": cat, "filial": filial, "forma_pagamento": random.choice(
                            ["Boleto", "PIX", "Transferência", "Cartão"]),
                        "valor_orcado": orcado, "valor_realizado": real, "status": status,
                    })
    return pd.DataFrame(linhas)


def gerar_rh(ano, mes, quadro):
    linhas = []
    for f in quadro:
        if f["admissao"] > date(ano, mes, 28):
            continue
        deslig = f["desligamento"] if f["desligamento"] and f["desligamento"].year == ano \
            and f["desligamento"].month == mes else None
        if f["desligamento"] and f["desligamento"] < date(ano, mes, 1):
            continue
        linhas.append({
            "mes_ref": f"{ano}-{mes:02d}", "matricula": f["matricula"], "nome": f["nome"],
            "cargo": f["cargo"], "departamento": f["depto"], "filial": f["filial"],
            "salario": f["salario"], "data_admissao": f["admissao"], "data_desligamento": deslig,
            "horas_extras": random.choice([0, 0, 0, 4, 8, 12, 20]),
            "faltas": random.choices([0, 1, 2, 3], weights=[75, 15, 7, 3])[0],
            "nota_avaliacao": round(random.uniform(2.5, 5), 1),
        })
    return pd.DataFrame(linhas)


def montar_quadro(n=130):
    quadro = []
    for i in range(n):
        depto = random.choices(list(CARGOS), weights=[35, 30, 12, 10, 13])[0]
        cargo = random.choice(CARGOS[depto])
        adm = date(2018, 1, 1) + timedelta(days=random.randint(0, 3000))
        desl = None
        if random.random() < 0.12:
            desl = date(2026, random.randint(1, 11), random.randint(1, 28))
            if desl <= adm:
                desl = None
        quadro.append({
            "matricula": f"M{1000 + i}", "nome": fake.name(), "cargo": cargo, "depto": depto,
            "filial": random.choice(list(FILIAIS)),
            "salario": round(SAL_BASE[cargo] * random.uniform(0.9, 1.25), 2),
            "admissao": adm, "desligamento": desl,
        })
    return quadro


def gerar_marketing(ano, mes):
    linhas = []
    ativas = random.sample(CAMPANHAS, random.randint(3, 5))
    for nome, canal in ativas:
        cid = f"CMP-{zlib.crc32(nome.encode()) % 9000 + 1000}"
        for d in dias_do_mes(ano, mes):
            inv = round(random.uniform(150, 1800) * sazonalidade(mes), 2)
            imp = int(inv * random.uniform(60, 140))
            cli = int(imp * random.uniform(0.008, 0.035))
            leads = int(cli * random.uniform(0.06, 0.2))
            linhas.append({
                "campanha_id": cid, "campanha": nome, "canal": canal, "data": d,
                "regiao": random.choice(["Sudeste", "Sul", "Nordeste", "Centro-Oeste"]),
                "investimento": inv, "impressoes": imp, "cliques": cli, "leads": leads,
                "conversoes": int(leads * random.uniform(0.1, 0.4)),
            })
    return pd.DataFrame(linhas)


# ---------------------------------------------------------------- execução
def main():
    contador = [0]
    quadro = montar_quadro()
    resumo = []
    for ano, mes in MESES:
        v = gerar_vendas(ano, mes, contador)
        receita = v[v.status == "Faturado"].valor_total.sum()
        l = gerar_logistica(v, ano, mes)
        f = gerar_financeiro(ano, mes, receita)
        r = gerar_rh(ano, mes, quadro)
        m = gerar_marketing(ano, mes)

        # --- sujeira intencional (será tratada na Silver / apontada pelo agente de IA)
        v = sujar(v, "cliente")
        l = sujar(l)
        f = sujar(f)
        # Vendas de mar/jun/set: datas como texto dd/mm/aaaa
        if mes in (3, 6, 9):
            v["data_pedido"] = pd.to_datetime(v["data_pedido"]).dt.strftime("%d/%m/%Y")
        # Logística de abr/jul: coluna com nome diferente
        if mes in (4, 7):
            l = l.rename(columns={"custo_frete": "Frete (R$)"})
        # Marketing: alguns nulos
        m.loc[m.sample(frac=0.02, random_state=mes).index, "leads"] = None

        for setor, df in [("vendas", v), ("logistica", l), ("financeiro", f), ("rh", r), ("marketing", m)]:
            salvar(df, setor, ano, mes)
            resumo.append((setor, ano, mes, len(df)))

    # --- arquivos inválidos para testar o agente de IA
    inv = RAIZ / "_arquivos_invalidos"
    inv.mkdir(parents=True, exist_ok=True)
    pd.DataFrame({"coluna_x": [1, 2], "coluna_y": ["a", "b"]}).to_excel(
        inv / "vendas_2026-12_layout_errado.xlsx", index=False)
    pd.DataFrame(columns=["pedido_id", "data_pedido"]).to_excel(
        inv / "vendas_2026-12_vazio.xlsx", index=False)
    pd.DataFrame({"valor_total": ["abc", "-999999", "n/d"], "status": ["?", "?", "?"]}).to_excel(
        inv / "financeiro_2026-12_valores_invalidos.xlsx", index=False)

    df = pd.DataFrame(resumo, columns=["setor", "ano", "mes", "linhas"])
    print(df.groupby("setor").linhas.sum().to_string())
    print(f"\nArquivos gerados em: {RAIZ}")


if __name__ == "__main__":
    main()
