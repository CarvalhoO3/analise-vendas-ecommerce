"""
Análise de vendas de e-commerce com dados públicos da Olist.

O que faz:
1. Confere e carrega os CSVs da pasta dados/ num banco SQLite (em memória).
2. Roda as consultas da pasta sql/ e salva cada resultado em resultados/.
3. Gera os gráficos em graficos/.
4. Escreve resultados/numeros.json, resultados/conclusoes.md e painel.html
   (a partir do modelo painel_modelo.html, com os dados embutidos em JSON).

Como rodar:  python -I analise.py
"""
import html
import json
import math
import re
import sqlite3
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
from PIL import Image
from matplotlib.ticker import FuncFormatter

PASTA = Path(__file__).resolve().parent
DADOS = PASTA / "dados"
SQL = PASTA / "sql"
GRAFICOS = PASTA / "graficos"
RESULTADOS = PASTA / "resultados"

# tabela no banco: (arquivo CSV, colunas usadas)
TABELAS = {
    "orders": ("olist_orders_dataset.csv", [
        "order_id", "customer_id", "order_status", "order_purchase_timestamp",
        "order_delivered_customer_date", "order_estimated_delivery_date"]),
    "order_items": ("olist_order_items_dataset.csv", [
        "order_id", "order_item_id", "product_id", "price", "freight_value"]),
    "customers": ("olist_customers_dataset.csv", [
        "customer_id", "customer_unique_id", "customer_state"]),
    "products": ("olist_products_dataset.csv", [
        "product_id", "product_category_name"]),
    "reviews": ("olist_order_reviews_dataset.csv", [
        "review_id", "order_id", "review_score", "review_answer_timestamp"]),
}
# colunas que deveriam ser únicas em cada tabela
CHAVES = {
    "orders": ["order_id"],
    "order_items": ["order_id", "order_item_id"],
    "customers": ["customer_id"],
    "products": ["product_id"],
}

AZUL = "#1f5c52"
LARANJA = "#d08a3c"
VERMELHO = "#b3472a"
CINZA = "#8f978f"
MESES = "jan fev mar abr mai jun jul ago set out nov dez".split()

plt.rcParams.update({
    "font.size": 11,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.edgecolor": "#b0b8c1",
    "axes.titlesize": 13,
    "axes.titleweight": "bold",
    "axes.titlelocation": "left",
    "axes.titlepad": 12,
    "text.color": "#222222",
    "axes.labelcolor": "#444444",
    "xtick.color": "#444444",
    "ytick.color": "#444444",
})


# ---------- formatação no padrão brasileiro ----------

def br(valor, casas=1):
    texto = f"{valor:,.{casas}f}"
    return texto.replace(",", "_").replace(".", ",").replace("_", ".")


def reais(valor, casas=2):
    return "R$ " + br(valor, casas)


def milhoes(valor):
    return "R$ " + br(valor / 1e6, 1) + " mi"


def rotulo_mes(mes):
    ano, numero = mes.split("-")
    return f"{MESES[int(numero) - 1]}/{ano[2:]}"


def nome_categoria(categoria):
    return categoria.replace("_", " ").capitalize()


# ---------- 1. dados ----------

def carregar_banco():
    faltando = [arq for arq, _ in TABELAS.values() if not (DADOS / arq).exists()]
    if faltando:
        raise SystemExit("Faltam arquivos em dados/: " + ", ".join(faltando)
                         + "\nVeja a parte 'Como rodar' do README.")

    con = sqlite3.connect(":memory:")
    print("Conferência dos dados")
    for tabela, (arquivo, colunas) in TABELAS.items():
        df = pd.read_csv(DADOS / arquivo, usecols=colunas)
        linha = f"  {tabela}: {len(df):,} linhas".replace(",", ".")
        if tabela in CHAVES:
            repetidas = int(df.duplicated(subset=CHAVES[tabela]).sum())
            linha += f", {repetidas} chaves repetidas"
        vazios = df.isna().sum()
        vazios = vazios[vazios > 0]
        if len(vazios):
            linha += ", vazios: " + ", ".join(f"{c}={n}" for c, n in vazios.items())
        print(linha)
        df.to_sql(tabela, con, index=False)
    return con


def rodar_consultas(con):
    RESULTADOS.mkdir(exist_ok=True)
    resultados = {}
    for arquivo in sorted(SQL.glob("*.sql")):
        df = pd.read_sql_query(arquivo.read_text(encoding="utf-8"), con)
        df.to_csv(RESULTADOS / f"{arquivo.stem}.csv", index=False, encoding="utf-8-sig")
        resultados[arquivo.stem] = df
        print(f"\n{arquivo.name}\n{df.to_string(index=False)}")
    return resultados


# ---------- 2. gráficos ----------

def salvar(fig, nome):
    fig.tight_layout()
    fig.savefig(GRAFICOS / nome, dpi=150, bbox_inches="tight", facecolor="white")
    plt.close(fig)


def grafico_faturamento(df):
    fig, ax = plt.subplots(figsize=(11, 4.2))
    x = list(range(len(df)))
    ax.plot(x, df["faturamento"], color=AZUL, linewidth=2.5, marker="o", markersize=4)
    ax.fill_between(x, df["faturamento"], color=AZUL, alpha=0.08)
    ax.set_xticks(x[::2])
    ax.set_xticklabels([rotulo_mes(m) for m in df["mes"]][::2])
    ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: milhoes(v)))
    ax.set_ylim(0, df["faturamento"].max() * 1.15)
    ax.grid(axis="y", color="#e6e9ed")
    ax.set_axisbelow(True)
    i = int(df["faturamento"].idxmax())
    pico = df["faturamento"][i]
    ax.annotate(f"Pico: {rotulo_mes(df['mes'][i])}\n{milhoes(pico)}",
                xy=(i, pico), xytext=(-70, -5), textcoords="offset points",
                ha="right", va="center", fontsize=10,
                arrowprops=dict(arrowstyle="-", color=CINZA))
    ax.set_title("Faturamento mensal (produtos, sem frete)")
    salvar(fig, "faturamento_mensal.png")


def grafico_categorias(df):
    df = df.head(10).iloc[::-1]
    fig, ax = plt.subplots(figsize=(8, 5))
    nomes = [nome_categoria(c) for c in df["categoria"]]
    ax.barh(nomes, df["faturamento"], color=AZUL, height=0.65)
    for y, (valor, pct) in enumerate(zip(df["faturamento"], df["participacao_pct"])):
        ax.text(valor, y, f"  {milhoes(valor)} ({br(pct)}%)", va="center", fontsize=10)
    ax.set_xlim(0, df["faturamento"].max() * 1.45)
    ax.xaxis.set_visible(False)
    ax.spines["bottom"].set_visible(False)
    ax.set_title("Top 10 categorias por faturamento")
    salvar(fig, "top_categorias.png")


def grafico_atraso(df):
    fig, ax = plt.subplots(figsize=(8, 5))
    cores = [AZUL, LARANJA, VERMELHO][:len(df)]
    barras = ax.bar(range(len(df)), df["nota_media"], color=cores, width=0.6)
    for barra, nota, ruins in zip(barras, df["nota_media"], df["pct_notas_1_ou_2"]):
        meio = barra.get_x() + barra.get_width() / 2
        ax.text(meio, nota + 0.08, br(nota, 2), ha="center", fontsize=13, fontweight="bold")
        ax.text(meio, 0.25, f"{br(ruins)}% deram\nnota 1 ou 2", ha="center",
                fontsize=9.5, color="white")
    ax.set_xticks(range(len(df)))
    ax.set_xticklabels([f"{faixa}\n{br(pct)}% dos pedidos"
                        for faixa, pct in zip(df["faixa"], df["pct_pedidos"])])
    ax.set_ylim(0, 5.4)
    ax.set_ylabel("Nota média (1 a 5)")
    ax.set_title("Atraso na entrega x nota da avaliação")
    salvar(fig, "atraso_avaliacao.png")


def grafico_estados(df):
    df = df.head(10).iloc[::-1]
    fig, ax = plt.subplots(figsize=(8, 5))
    ax.barh(df["estado"], df["participacao_pct"], color=AZUL, height=0.65)
    for y, (pct, ticket) in enumerate(zip(df["participacao_pct"], df["ticket_medio"])):
        ax.text(pct, y, f"  {br(pct)}%  (ticket {reais(ticket, 0)})", va="center", fontsize=10)
    ax.set_xlim(0, df["participacao_pct"].max() * 1.6)
    ax.xaxis.set_visible(False)
    ax.spines["bottom"].set_visible(False)
    ax.set_title("Top 10 estados: fatia dos pedidos")
    salvar(fig, "estados.png")


def grafico_recompra(df):
    df = df.iloc[::-1]
    fig, ax = plt.subplots(figsize=(8, 3.2))
    cores = [AZUL if g != "1 pedido" else CINZA for g in df["grupo"]]
    ax.barh(df["grupo"], df["pct_clientes"], color=cores, height=0.6)
    for y, (pct, n) in enumerate(zip(df["pct_clientes"], df["clientes"])):
        ax.text(pct, y, f"  {br(pct, 2)}%  ({br(n, 0)} clientes)", va="center", fontsize=10)
    ax.set_xlim(0, 135)
    ax.xaxis.set_visible(False)
    ax.spines["bottom"].set_visible(False)
    ax.set_title("Quantos pedidos cada cliente fez")
    salvar(fig, "recompra.png")


# ---------- 3. estatística do achado principal ----------

Z95 = 1.959964


def wilson(sucessos, n):
    """Intervalo de 95% de Wilson para uma proporção, em %."""
    p = sucessos / n
    centro = (p + Z95**2 / (2 * n)) / (1 + Z95**2 / n)
    meia = Z95 * math.sqrt(p * (1 - p) / n + Z95**2 / (4 * n**2)) / (1 + Z95**2 / n)
    return 100 * (centro - meia), 100 * (centro + meia)


def comparar(a, b):
    """Diferença de médias b - a (Welch), com intervalo de 95% e p-valor.
    Com milhares de pedidos por grupo, a aproximação normal vale."""
    dif = b["media"] - a["media"]
    ep = math.sqrt(a["variancia"] / a["pedidos"] + b["variancia"] / b["pedidos"])
    z = dif / ep
    p = math.erfc(abs(z) / math.sqrt(2))
    pa, pb = a["notas_1_ou_2"] / a["pedidos"], b["notas_1_ou_2"] / b["pedidos"]
    ep_p = math.sqrt(pa * (1 - pa) / a["pedidos"] + pb * (1 - pb) / b["pedidos"])
    return {
        "dif_nota": dif, "dif_nota_ic_baixo": dif - Z95 * ep, "dif_nota_ic_alto": dif + Z95 * ep,
        "z": z, "p_valor": p,
        "dif_pp_ruins": 100 * (pb - pa),
        "dif_pp_ruins_ic_baixo": 100 * (pb - pa - Z95 * ep_p),
        "dif_pp_ruins_ic_alto": 100 * (pb - pa + Z95 * ep_p),
    }


def estatistica(r):
    """Grava resultados/estatistica_atraso.csv e devolve os números para o texto."""
    teste = r["09_atraso_teste"].set_index("grupo")
    prazo, longo = teste.loc["no_prazo"], teste.loc["atraso_8_ou_mais"]
    curto = teste.loc["atraso_1_a_7"]
    # todos os atrasados juntos (1 dia ou mais): junta as duas faixas pela variância combinada
    n = curto["pedidos"] + longo["pedidos"]
    media = (curto["pedidos"] * curto["media"] + longo["pedidos"] * longo["media"]) / n
    var = (curto["pedidos"] * (curto["variancia"] + curto["media"] ** 2)
           + longo["pedidos"] * (longo["variancia"] + longo["media"] ** 2)) / n - media ** 2
    todos = {"pedidos": n, "media": media, "variancia": var,
             "notas_1_ou_2": curto["notas_1_ou_2"] + longo["notas_1_ou_2"]}

    # comparação mais justa: só quem respondeu a pesquisa depois de receber. Fica de fora
    # o atraso de 8 dias ou mais, em que poucos responderam depois da entrega.
    def depois(g):
        return {"pedidos": g["pedidos"] - g["respondeu_antes_da_entrega"], "media": g["media_quem_respondeu_depois"],
                "variancia": g["variancia_quem_respondeu_depois"], "notas_1_ou_2": 0}
    cd = comparar(depois(prazo), depois(curto))

    linhas = []
    for nome, g in [("atraso_8_ou_mais", longo), ("atraso_1_ou_mais", todos)]:
        c = comparar(prazo, g)
        linhas.append({"comparacao": f"{nome} vs no_prazo", **{k: round(v, 6) for k, v in c.items()}})
    linhas.append({"comparacao": "atraso_1_a_7 vs no_prazo, só quem respondeu depois de receber",
                   **{k: round(cd[k], 6) for k in ["dif_nota", "dif_nota_ic_baixo", "dif_nota_ic_alto", "z", "p_valor"]}})
    for nome, g in [("no_prazo", prazo), ("atraso_8_ou_mais", longo)]:
        baixo, alto = wilson(g["notas_1_ou_2"], g["pedidos"])
        linhas.append({"comparacao": f"pct_notas_1_ou_2 {nome}", "ic_baixo": round(baixo, 4), "ic_alto": round(alto, 4)})

    # mesma comparação dentro de cada estado, média ponderada pelos pedidos atrasados
    est = r["08_atraso_mesmo_estado"].dropna(subset=["diferenca"])
    dif_estado = (est["diferenca"] * est["pedidos_atrasados"]).sum() / est["pedidos_atrasados"].sum()
    linhas.append({"comparacao": "atraso_1_ou_mais vs no_prazo, dentro do mesmo estado (ponderado)",
                   "dif_nota": round(dif_estado, 6)})
    pd.DataFrame(linhas).to_csv(RESULTADOS / "estatistica_atraso.csv", index=False, encoding="utf-8-sig")

    c8, c1 = comparar(prazo, longo), comparar(prazo, todos)
    rb, ra = wilson(prazo["notas_1_ou_2"], prazo["pedidos"]), wilson(longo["notas_1_ou_2"], longo["pedidos"])
    p_txt = "menor que 0,001" if c8["p_valor"] < 0.001 else br(c8["p_valor"], 3)
    return {
        "queda8": br(-c8["dif_nota"], 2),
        "queda8_ic": f"{br(-c8['dif_nota_ic_alto'], 2)} a {br(-c8['dif_nota_ic_baixo'], 2)}",
        "p_valor8": p_txt,
        "pedidos_prazo": br(int(prazo["pedidos"]), 0),
        "pedidos_atraso8": br(int(longo["pedidos"]), 0),
        "ruins_prazo_ic": f"{br(rb[0])}% a {br(rb[1])}%",
        "ruins_atraso8_ic": f"{br(ra[0])}% a {br(ra[1])}%",
        "queda1": br(-c1["dif_nota"], 2),
        "queda1_ic": f"{br(-c1['dif_nota_ic_alto'], 2)} a {br(-c1['dif_nota_ic_baixo'], 2)}",
        "queda_estado": br(-dif_estado, 2),
        "estados_com_queda": str(int((est["diferenca"] < 0).sum())),
        "estados_comparados": str(len(est)),
        "respondeu_antes8": br(int(longo["respondeu_antes_da_entrega"]), 0),
        "respondeu_depois8": br(int(longo["pedidos"] - longo["respondeu_antes_da_entrega"]), 0),
        "respondeu_antes_curto_pct": br(100 * curto["respondeu_antes_da_entrega"] / curto["pedidos"]),
        "depois_curto_pedidos": br(int(curto["pedidos"] - curto["respondeu_antes_da_entrega"]), 0),
        "depois_curto_nota": br(curto["media_quem_respondeu_depois"], 2),
        "depois_prazo_nota": br(prazo["media_quem_respondeu_depois"], 2),
        "queda_depois": br(-cd["dif_nota"], 2),
        "queda_depois_ic": f"{br(-cd['dif_nota_ic_alto'], 2)} a {br(-cd['dif_nota_ic_baixo'], 2)}",
    }


# ---------- 4. números e conclusões ----------

def calcular_numeros(r):
    fat = r["01_faturamento_mensal"]
    tic = r["02_ticket_medio"].iloc[0]
    cat = r["03_top_categorias"]
    atr = r["04_atraso_x_avaliacao"]
    est = r["05_estados"]
    rec = r["06_recompra"]
    dia = r["07_atraso_por_dia"].set_index("dias")

    pico = fat.loc[fat["faturamento"].idxmax()]
    sem1_2017 = fat[fat["mes"].between("2017-01", "2017-06")]["faturamento"].sum()
    sem1_2018 = fat[fat["mes"].between("2018-01", "2018-06")]["faturamento"].sum()
    crescimento = 100 * (sem1_2018 / sem1_2017 - 1)

    no_prazo = atr[atr["ordem"] == 1].iloc[0]
    atraso_8 = atr[atr["ordem"] == 3].iloc[0]
    pct_atrasados = 100 * atr[atr["ordem"] > 1]["pedidos"].sum() / atr["pedidos"].sum()

    clientes = rec["clientes"].sum()
    so_um = rec[rec["grupo"] == "1 pedido"]["clientes"].sum()
    recompra = 100 * (clientes - so_um) / clientes

    t = {
        "periodo": f"{rotulo_mes(fat['mes'].iloc[0])} a {rotulo_mes(fat['mes'].iloc[-1])}",
        "faturamento": milhoes(fat["faturamento"].sum()),
        "pedidos": br(int(tic["pedidos"]), 0),
        "ticket": reais(tic["ticket_medio"]),
        "frete_pct": br(tic["frete_pct_do_total"]),
        "pico_mes": rotulo_mes(pico["mes"]),
        "pico_valor": milhoes(pico["faturamento"]),
        "sem1_2017": milhoes(sem1_2017),
        "sem1_2018": milhoes(sem1_2018),
        "crescimento": br(abs(crescimento)),
        "crescimento_sentido": "maior" if crescimento >= 0 else "menor",
        "cat_lider": nome_categoria(cat["categoria"].iloc[0]),
        "cat_lider_pct": br(cat["participacao_pct"].iloc[0]),
        "top3_cat_pct": br(cat["participacao_pct"].head(3).sum()),
        "nota_prazo": br(no_prazo["nota_media"], 2),
        "nota_atraso8": br(atraso_8["nota_media"], 2),
        "ruins_prazo": br(no_prazo["pct_notas_1_ou_2"]),
        "ruins_atraso8": br(atraso_8["pct_notas_1_ou_2"]),
        "pct_atrasados": br(pct_atrasados),
        "estado_lider": est["estado"].iloc[0],
        "estado_lider_pct": br(est["participacao_pct"].iloc[0]),
        "top3_estados": ", ".join(est["estado"].head(3)),
        "top3_estados_pct": br(est["participacao_pct"].head(3).sum()),
        "recompra_pct": br(recompra),
        "clientes": br(int(clientes), 0),
        "nota_dia1": br(dia.loc[1, "nota_media"], 2),
        "nota_dia3": br(dia.loc[3, "nota_media"], 2),
    }
    t.update(estatistica(r))

    extra_pico = " (mês da Black Friday)" if pico["mes"] == "2017-11" else ""
    conclusoes = [
        f"Crescimento: o 1º semestre de 2018 faturou {t['sem1_2018']}, "
        f"{t['crescimento']}% {t['crescimento_sentido']} que o 1º semestre de 2017 "
        f"({t['sem1_2017']}). O melhor mês foi {t['pico_mes']}{extra_pico}, "
        f"com {t['pico_valor']}.",
        f"Ticket médio: cada pedido custou em média {t['ticket']} ao cliente, "
        f"e o frete representa {t['frete_pct']}% desse valor.",
        f"Categorias: a líder é {t['cat_lider']}, com {t['cat_lider_pct']}% do faturamento. "
        f"As 3 maiores somam {t['top3_cat_pct']}%.",
        f"Atraso e nota: pedidos que chegaram no prazo têm nota média "
        f"{t['nota_prazo']}; com 8 dias ou mais de atraso, {t['nota_atraso8']}. "
        f"As notas 1 ou 2 sobem de {t['ruins_prazo']}% para {t['ruins_atraso8']}%. "
        f"{t['pct_atrasados']}% dos pedidos entregues e avaliados chegaram atrasados. "
        f"A queda de {t['queda8']} pontos tem intervalo de 95% de {t['queda8_ic']} (p {t['p_valor8']}), "
        f"e comparando pedidos do mesmo estado ela continua em {t['queda_estado']} pontos "
        f"para qualquer atraso. Cuidado: em {t['respondeu_antes8']} dos {t['pedidos_atraso8']} pedidos com "
        f"8 dias ou mais, o cliente respondeu a pesquisa antes de o produto chegar. Na faixa de 1 a 7 dias, "
        f"entre quem respondeu já com o produto em mãos, a nota fica {t['queda_depois']} ponto abaixo "
        f"da de quem recebeu no prazo (intervalo de {t['queda_depois_ic']}).",
        f"Concentração e recompra: {t['estado_lider']} responde por {t['estado_lider_pct']}% "
        f"dos pedidos e {t['top3_estados']} somam {t['top3_estados_pct']}%. "
        f"Só {t['recompra_pct']}% dos {t['clientes']} clientes compraram mais de uma vez.",
    ]
    return t, conclusoes


# ---------- 5. painel ----------

def linhas_tabela(linhas):
    """Cada linha é uma lista de (texto, classe) e vira um <tr> já escapado."""
    saida = []
    for celulas in linhas:
        tds = "".join(f'<td class="{c}">{html.escape(str(v))}</td>' if c else f"<td>{html.escape(str(v))}</td>"
                      for v, c in celulas)
        saida.append(f"              <tr>{tds}</tr>")
    return "\n".join(saida)


def gerar_painel(t, r):
    """Preenche painel_modelo.html com os números e os dados das consultas."""
    fat = r["01_faturamento_mensal"]
    tic = r["02_ticket_medio"].iloc[0]
    cat = r["03_top_categorias"]
    atr = r["04_atraso_x_avaliacao"]
    est = r["05_estados"]
    rec = r["06_recompra"]
    dia = r["07_atraso_por_dia"]
    e = {k: html.escape(str(v)) for k, v in t.items()}

    def lista_br(itens):
        return ", ".join(itens[:-1]) + " e " + itens[-1]

    extra_pico = ", mês da Black Friday" if t["pico_mes"] == "nov/17" else ""
    respostas = {
        "resposta_vendas": (
            f"O 1º semestre de 2018 faturou {e['sem1_2018']}, <mark>{e['crescimento']}% "
            f"{e['crescimento_sentido']}</mark> que o de 2017 ({e['sem1_2017']}). "
            f"O melhor mês foi {e['pico_mes']}{extra_pico}, com {e['pico_valor']}."),
        "resposta_categorias": (
            f"{e['cat_lider']} lidera com <mark>{e['cat_lider_pct']}%</mark> do faturamento. "
            f"As 3 maiores somam {e['top3_cat_pct']}%."),
        "resposta_atraso": (
            f"No prazo, a nota média é {e['nota_prazo']}. Com 8 dias ou mais de atraso, cai para "
            f"<mark>{e['nota_atraso8']}</mark>, e as notas 1 ou 2 vão de {e['ruins_prazo']}% para "
            f"{e['ruins_atraso8']}%."),
        "resposta_estados": (
            f"{e['estado_lider']} sozinho faz <mark>{e['estado_lider_pct']}%</mark> dos pedidos, e "
            f"{html.escape(lista_br(list(est['estado'].head(3))))} somam {e['top3_estados_pct']}%."),
        "resposta_clientes": (
            f"O pedido médio sai por {e['ticket']}, e {e['frete_pct']}% disso é frete. Só "
            f"<mark>{e['recompra_pct']}%</mark> dos {e['clientes']} clientes compraram mais de uma vez."),
    }

    linhas_meses = linhas_tabela(
        [[(rotulo_mes(m), ""), (reais(v, 0), "n"), (br(p, 0), "n")]
         for m, p, v in zip(fat["mes"], fat["pedidos"], fat["faturamento"])])
    linhas_categorias = linhas_tabela(
        [[(f"{i}º", "posicao col-opc"), (nome_categoria(c), "quebra"), (reais(v, 0), "n"), (br(p, 0), "n col-opc"),
          (f"{br(pct)}%", "n")]
         for i, (c, p, v, pct) in enumerate(zip(cat["categoria"], cat["pedidos"],
                                                cat["faturamento"], cat["participacao_pct"]), start=1)])
    linhas_estados = linhas_tabela(
        [[(f"{i}º", "posicao col-opc"), (uf, ""), (br(p, 0), "n"), (f"{br(pct)}%", "n"), (reais(tk), "n")]
         for i, (uf, p, pct, tk) in enumerate(zip(est["estado"], est["pedidos"],
                                                 est["participacao_pct"], est["ticket_medio"]), start=1)])

    faixas = []
    for _, f in atr.iterrows():
        classe = ' class="critica"' if f["ordem"] == atr["ordem"].max() else ""
        faixas.append(
            f'        <li{classe}><span class="faixa-nota">{br(f["nota_media"], 2)}</span>'
            f'<span class="faixa-nome">{html.escape(f["faixa"])}</span>'
            f'<span class="faixa-det">{br(f["pct_pedidos"])}% dos pedidos · '
            f'{br(f["pct_notas_1_ou_2"])}% deram nota 1 ou 2</span></li>')

    # barras de composição: ticket (produtos + frete) e pedidos por cliente
    produto, frete = tic["ticket_medio_sem_frete"], tic["frete_medio"]
    cores = ["c1", "c2", "c3"]
    seg_ticket = (f'<span class="c1" style="flex:{produto}"></span>'
                  f'<span class="c2" style="flex:{frete}"></span>')
    seg_rec = "".join(f'<span class="{"c-cinza" if g == "1 pedido" else cores[i]}" style="flex:{pct}"></span>'
                      for i, (g, pct) in enumerate(zip(rec["grupo"], rec["pct_clientes"])))
    leg_rec = "".join(
        f'<li><i class="{"c-cinza" if g == "1 pedido" else cores[i]}" aria-hidden="true"></i>'
        f'<b>{br(pct, 2)}%</b> <span>{html.escape(g)} ({br(n, 0)} clientes)</span></li>'
        for i, (g, n, pct) in enumerate(zip(rec["grupo"], rec["clientes"], rec["pct_clientes"])))
    composicoes = f"""        <div class="composicao">
          <h3>Do que é feito o ticket médio de {e['ticket']}</h3>
          <div class="barra-comp" aria-hidden="true">{seg_ticket}</div>
          <ul class="comp-legenda">
            <li><i class="c1" aria-hidden="true"></i><b>{reais(produto)}</b> <span>produtos</span></li>
            <li><i class="c2" aria-hidden="true"></i><b>{reais(frete)}</b> <span>frete ({e['frete_pct']}% do valor pago)</span></li>
          </ul>
        </div>
        <div class="composicao">
          <h3>Quantos pedidos cada um dos {e['clientes']} clientes fez</h3>
          <div class="barra-comp" aria-hidden="true">{seg_rec}</div>
          <ul class="comp-legenda">{leg_rec}</ul>
        </div>"""

    # minigráfico do topo: a mesma série mensal em SVG estático (aparece mesmo sem JavaScript)
    larg, alt, folga = 360, 120, 10
    valores = list(fat["faturamento"])
    topo_v = max(valores)
    pontos = [(folga + i * (larg - 2 * folga) / (len(valores) - 1), alt - folga - v / topo_v * (alt - 3 * folga))
              for i, v in enumerate(valores)]
    linha = " ".join(f"{'M' if i == 0 else 'L'}{x:.1f} {y:.1f}" for i, (x, y) in enumerate(pontos))
    xp, yp = pontos[valores.index(topo_v)]
    mini_grafico = (
        f'        <svg viewBox="0 0 {larg} {alt}" aria-hidden="true" focusable="false">'
        f'<line x1="{folga}" x2="{larg - folga}" y1="{alt - folga}" y2="{alt - folga}" stroke="rgba(33,40,35,.35)"/>'
        f'<path d="{linha} L{pontos[-1][0]:.1f} {alt - folga} L{folga} {alt - folga} Z" fill="#1F5C52" fill-opacity=".1"/>'
        f'<path d="{linha}" fill="none" stroke="#1F5C52" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"/>'
        f'<circle cx="{xp:.1f}" cy="{yp:.1f}" r="5" fill="#E07A4F" stroke="#212823" stroke-width="1.5"/></svg>')

    dados = {
        "mensal": [{"rotulo": rotulo_mes(m), "pedidos": int(p), "faturamento": float(v)}
                   for m, p, v in zip(fat["mes"], fat["pedidos"], fat["faturamento"])],
        "categorias": [{"posicao": i, "nome": nome_categoria(c), "pedidos": int(p),
                        "faturamento": float(v), "pct": float(pct)}
                       for i, (c, p, v, pct) in enumerate(zip(cat["categoria"], cat["pedidos"],
                                                              cat["faturamento"], cat["participacao_pct"]), start=1)],
        "dias": [{"dias": int(d), "pedidos": int(p), "nota": float(n), "ruins": float(rr)}
                 for d, p, n, rr in zip(dia["dias"], dia["pedidos"], dia["nota_media"], dia["pct_notas_1_ou_2"])],
        "estados": [{"uf": uf, "pedidos": int(p), "pct": float(pct), "ticket": float(tk)}
                    for uf, p, pct, tk in zip(est["estado"], est["pedidos"],
                                              est["participacao_pct"], est["ticket_medio"])],
    }
    # "</" escapado para o JSON não fechar a tag <script> por engano
    dados_json = json.dumps(dados, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")

    trocas = dict(e)
    trocas.update(respostas)
    trocas.update({
        "total_categorias": str(len(cat)),
        "linhas_meses": linhas_meses,
        "linhas_categorias": linhas_categorias,
        "linhas_estados": linhas_estados,
        "faixas_atraso": "\n".join(faixas),
        "composicoes": composicoes,
        "dados_json": dados_json,
        "mini_grafico": mini_grafico,
    })
    # largura e altura reais dos PNG de reserva, para a página não pular ao carregar
    for png in GRAFICOS.glob("*.png"):
        largura, altura = Image.open(png).size
        trocas[f"tam_{png.stem}"] = f'width="{largura}" height="{altura}"'

    painel = (PASTA / "painel_modelo.html").read_text(encoding="utf-8")
    for chave, valor in trocas.items():
        painel = painel.replace("{{" + chave + "}}", valor)
    sobrou = sorted(set(re.findall(r"\{\{(\w+)\}\}", painel)))
    if sobrou:
        raise SystemExit("painel_modelo.html tem campos sem valor: " + ", ".join(sobrou))
    (PASTA / "painel.html").write_text(painel, encoding="utf-8")


def main():
    GRAFICOS.mkdir(exist_ok=True)
    con = carregar_banco()
    r = rodar_consultas(con)
    con.close()

    grafico_faturamento(r["01_faturamento_mensal"])
    grafico_categorias(r["03_top_categorias"])
    grafico_atraso(r["04_atraso_x_avaliacao"])
    grafico_estados(r["05_estados"])
    grafico_recompra(r["06_recompra"])

    t, conclusoes = calcular_numeros(r)
    (RESULTADOS / "numeros.json").write_text(
        json.dumps({"texto": t, "conclusoes": conclusoes}, ensure_ascii=False, indent=2),
        encoding="utf-8")
    (RESULTADOS / "conclusoes.md").write_text(
        "\n".join(f"{i}. {c}" for i, c in enumerate(conclusoes, start=1)) + "\n",
        encoding="utf-8")
    gerar_painel(t, r)

    print("\nConclusões")
    for i, c in enumerate(conclusoes, start=1):
        print(f"  {i}. {c}")
    print("\nPronto: graficos/, resultados/ e painel.html atualizados.")


if __name__ == "__main__":
    main()
