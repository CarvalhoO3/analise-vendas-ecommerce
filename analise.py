"""
Análise de vendas de e-commerce com dados públicos da Olist.

O que faz:
1. Confere e carrega os CSVs da pasta dados/ num banco SQLite (em memória).
2. Roda as consultas da pasta sql/ e salva cada resultado em resultados/.
3. Gera os gráficos em graficos/.
4. Escreve resultados/numeros.json, resultados/conclusoes.md e painel.html.

Como rodar:  python -I analise.py
"""
import html
import json
import sqlite3
from pathlib import Path
from string import Template

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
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
        "review_id", "order_id", "review_score"]),
}
# colunas que deveriam ser únicas em cada tabela
CHAVES = {
    "orders": ["order_id"],
    "order_items": ["order_id", "order_item_id"],
    "customers": ["customer_id"],
    "products": ["product_id"],
}

AZUL = "#1f4e79"
LARANJA = "#d9822b"
VERMELHO = "#b23a3a"
CINZA = "#8a96a3"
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
    df = df.iloc[::-1]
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
    df = df.iloc[::-1]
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


# ---------- 3. números e conclusões ----------

def calcular_numeros(r):
    fat = r["01_faturamento_mensal"]
    tic = r["02_ticket_medio"].iloc[0]
    cat = r["03_top_categorias"]
    atr = r["04_atraso_x_avaliacao"]
    est = r["05_estados"]
    rec = r["06_recompra"]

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
    }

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
        f"Atraso derruba a nota: pedidos que chegaram no prazo têm nota média "
        f"{t['nota_prazo']}; com 8 dias ou mais de atraso, {t['nota_atraso8']}. "
        f"As notas 1 ou 2 sobem de {t['ruins_prazo']}% para {t['ruins_atraso8']}%. "
        f"{t['pct_atrasados']}% dos pedidos entregues e avaliados chegaram atrasados.",
        f"Concentração e recompra: {t['estado_lider']} responde por {t['estado_lider_pct']}% "
        f"dos pedidos e {t['top3_estados']} somam {t['top3_estados_pct']}%. "
        f"Só {t['recompra_pct']}% dos {t['clientes']} clientes compraram mais de uma vez.",
    ]
    return t, conclusoes


# ---------- 4. painel ----------

PAINEL = Template("""<!DOCTYPE html>
<html lang="pt-BR">
<head>
<meta charset="utf-8">
<title>Painel de vendas de e-commerce | Olist</title>
<style>
  * { box-sizing: border-box; }
  body { margin: 0; background: #f3f5f8; color: #1d2733;
         font-family: "Segoe UI", Roboto, Arial, sans-serif; }
  .pagina { width: 1200px; margin: 0 auto; padding: 40px 44px 28px; background: #fff; }
  header { border-bottom: 3px solid #1f4e79; padding-bottom: 18px; margin-bottom: 26px; }
  .rotulo { font-size: 13px; letter-spacing: .08em; text-transform: uppercase; color: #5b6b7c; }
  h1 { margin: 6px 0 6px; font-size: 30px; }
  .sub { margin: 0; color: #4a5a6a; font-size: 16px; }
  .kpis { display: grid; grid-template-columns: repeat(5, 1fr); gap: 14px; margin-bottom: 26px; }
  .kpi { background: #f6f8fb; border-left: 4px solid #1f4e79; padding: 14px 16px; border-radius: 4px; }
  .kpi.alerta { border-left-color: #b23a3a; }
  .kpi .valor { font-size: 26px; font-weight: 700; }
  .kpi .nome { font-size: 13px; color: #5b6b7c; margin-top: 4px; }
  .achados { background: #fbfcfd; border: 1px solid #e3e7ec; border-radius: 6px;
             padding: 14px 22px; margin-bottom: 26px; }
  .achados h2 { font-size: 16px; margin: 4px 0 8px; }
  .achados li { margin: 6px 0; line-height: 1.45; font-size: 15px; }
  .grade { display: grid; grid-template-columns: 1fr 1fr; gap: 22px; }
  .grade .largo { grid-column: 1 / 3; }
  .grade img { width: 100%; border: 1px solid #edf0f3; border-radius: 6px; }
  footer { margin-top: 26px; padding-top: 14px; border-top: 1px solid #e3e7ec;
           font-size: 12.5px; color: #5b6b7c; display: flex; justify-content: space-between; }
</style>
</head>
<body>
<div class="pagina">
  <header>
    <div class="rotulo">Projeto de análise de dados</div>
    <h1>Vendas de um marketplace brasileiro, $periodo</h1>
    <p class="sub">$pedidos pedidos reais e anonimizados da Olist, analisados com SQL e Python</p>
  </header>

  <section class="kpis">
    <div class="kpi"><div class="valor">$faturamento</div><div class="nome">Faturamento em produtos</div></div>
    <div class="kpi"><div class="valor">$pedidos</div><div class="nome">Pedidos no período</div></div>
    <div class="kpi"><div class="valor">$ticket</div><div class="nome">Ticket médio (com frete)</div></div>
    <div class="kpi alerta"><div class="valor">$pct_atrasados%</div><div class="nome">Entregas com atraso</div></div>
    <div class="kpi alerta"><div class="valor">$recompra_pct%</div><div class="nome">Clientes que compraram de novo</div></div>
  </section>

  <section class="achados">
    <h2>O que os dados mostram</h2>
    <ul>
      <li>$achado1</li>
      <li>$achado2</li>
      <li>$achado3</li>
    </ul>
  </section>

  <section class="grade">
    <img class="largo" src="graficos/faturamento_mensal.png" alt="Faturamento mensal">
    <img src="graficos/atraso_avaliacao.png" alt="Atraso na entrega x nota da avaliação">
    <img src="graficos/top_categorias.png" alt="Top 10 categorias por faturamento">
    <img src="graficos/estados.png" alt="Top 10 estados por pedidos">
    <img src="graficos/recompra.png" alt="Pedidos por cliente">
  </section>

  <footer>
    <span>Fonte: Brazilian E-Commerce Public Dataset by Olist (Kaggle), licença CC BY-NC-SA 4.0</span>
    <span>Luan Carvalho · SQL (SQLite) · Python (pandas, matplotlib)</span>
  </footer>
</div>
</body>
</html>
""")


def gerar_painel(t, conclusoes):
    valores = {chave: html.escape(str(valor)) for chave, valor in t.items()}
    # no painel vão as conclusões de crescimento, atraso e concentração/recompra
    for n, indice in enumerate([0, 3, 4], start=1):
        valores[f"achado{n}"] = html.escape(conclusoes[indice])
    (PASTA / "painel.html").write_text(PAINEL.substitute(valores), encoding="utf-8")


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
    gerar_painel(t, conclusoes)

    print("\nConclusões")
    for i, c in enumerate(conclusoes, start=1):
        print(f"  {i}. {c}")
    print("\nPronto: graficos/, resultados/ e painel.html atualizados.")


if __name__ == "__main__":
    main()
