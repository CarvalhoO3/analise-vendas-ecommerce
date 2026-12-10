"""
Prepara as tabelas do painel de Power BI (modelo estrela) a partir dos CSVs da Olist.

Lê os CSVs da pasta ../dados/ (ver "Como rodar" no README) e grava em powerbi/dados/:
- fato_pedidos.csv : um pedido por linha (data, estado, cliente, valores, atraso e nota)
- fato_itens.csv   : um item por linha (pedido, categoria e preço)
- dim_estado.csv   : sigla, nome e região de cada estado

Mesmas regras das consultas SQL do projeto: jan/2017 a ago/2018, sem pedidos
cancelados ou indisponíveis, faturamento = preço dos itens (sem frete).

Como rodar:  python -I powerbi/preparar_tabelas.py
"""
from pathlib import Path

import pandas as pd

PASTA = Path(__file__).resolve().parent
DADOS = PASTA.parent / "dados"
SAIDA = PASTA / "dados"

ESTADOS = {
    "AC": ("Acre", "Norte"), "AL": ("Alagoas", "Nordeste"), "AP": ("Amapá", "Norte"),
    "AM": ("Amazonas", "Norte"), "BA": ("Bahia", "Nordeste"), "CE": ("Ceará", "Nordeste"),
    "DF": ("Distrito Federal", "Centro-Oeste"), "ES": ("Espírito Santo", "Sudeste"),
    "GO": ("Goiás", "Centro-Oeste"), "MA": ("Maranhão", "Nordeste"), "MT": ("Mato Grosso", "Centro-Oeste"),
    "MS": ("Mato Grosso do Sul", "Centro-Oeste"), "MG": ("Minas Gerais", "Sudeste"), "PA": ("Pará", "Norte"),
    "PB": ("Paraíba", "Nordeste"), "PR": ("Paraná", "Sul"), "PE": ("Pernambuco", "Nordeste"),
    "PI": ("Piauí", "Nordeste"), "RJ": ("Rio de Janeiro", "Sudeste"), "RN": ("Rio Grande do Norte", "Nordeste"),
    "RS": ("Rio Grande do Sul", "Sul"), "RO": ("Rondônia", "Norte"), "RR": ("Roraima", "Norte"),
    "SC": ("Santa Catarina", "Sul"), "SP": ("São Paulo", "Sudeste"), "SE": ("Sergipe", "Nordeste"),
    "TO": ("Tocantins", "Norte"),
}


def main():
    pedidos = pd.read_csv(DADOS / "olist_orders_dataset.csv", parse_dates=[
        "order_purchase_timestamp", "order_delivered_customer_date", "order_estimated_delivery_date"])
    itens = pd.read_csv(DADOS / "olist_order_items_dataset.csv", usecols=["order_id", "product_id", "price", "freight_value"])
    clientes = pd.read_csv(DADOS / "olist_customers_dataset.csv", usecols=["customer_id", "customer_unique_id", "customer_state"])
    produtos = pd.read_csv(DADOS / "olist_products_dataset.csv", usecols=["product_id", "product_category_name"])
    notas = pd.read_csv(DADOS / "olist_order_reviews_dataset.csv", usecols=["order_id", "review_score"])

    # período e status iguais aos das consultas SQL
    p = pedidos[~pedidos.order_status.isin(["canceled", "unavailable"])
                & (pedidos.order_purchase_timestamp >= "2017-01-01")
                & (pedidos.order_purchase_timestamp < "2018-09-01")]
    # só pedidos com itens (sem item não há venda)
    p = p[p.order_id.isin(itens.order_id)]

    valores = itens.groupby("order_id").agg(valor_itens=("price", "sum"), frete=("freight_value", "sum"))
    nota = notas.groupby("order_id").review_score.mean().rename("nota")  # média por pedido, cada pedido conta uma vez

    f = (p.merge(clientes, on="customer_id").merge(valores, on="order_id")
          .merge(nota, on="order_id", how="left"))
    entregue = (f.order_status == "delivered") & f.order_delivered_customer_date.notna() & f.order_estimated_delivery_date.notna()
    atraso = (f.order_delivered_customer_date.dt.normalize() - f.order_estimated_delivery_date.dt.normalize()).dt.days
    f["dias_atraso"] = atraso.where(entregue)
    f["faixa_atraso"] = pd.cut(f.dias_atraso, [-10_000, 0, 7, 10_000],
                               labels=["No prazo", "Atraso de 1 a 7 dias", "Atraso de 8 dias ou mais"]).astype(object)
    f["ordem_faixa"] = f.faixa_atraso.map({"No prazo": 1, "Atraso de 1 a 7 dias": 2, "Atraso de 8 dias ou mais": 3})

    fato = pd.DataFrame({
        "pedido_id": f.order_id,
        "data_compra": f.order_purchase_timestamp.dt.date,
        "uf": f.customer_state,
        "cliente_id": f.customer_unique_id,
        "valor_itens": f.valor_itens.round(2),
        "frete": f.frete.round(2),
        "dias_atraso": f.dias_atraso.astype("Int64"),
        "faixa_atraso": f.faixa_atraso,
        "ordem_faixa": f.ordem_faixa.astype("Int64"),
        "nota": f.nota.round(2),
    })

    it = itens[itens.order_id.isin(fato.pedido_id)].merge(produtos, on="product_id", how="left")
    fato_itens = pd.DataFrame({
        "pedido_id": it.order_id,
        "categoria": it.product_category_name.fillna("sem_categoria").str.replace("_", " ").str.capitalize(),
        "preco": it.price,
    })
    dim_estado = pd.DataFrame([(uf, n, r) for uf, (n, r) in ESTADOS.items()], columns=["uf", "estado", "regiao"])

    SAIDA.mkdir(exist_ok=True)
    fato.to_csv(SAIDA / "fato_pedidos.csv", index=False, encoding="utf-8")
    fato_itens.to_csv(SAIDA / "fato_itens.csv", index=False, encoding="utf-8")
    dim_estado.to_csv(SAIDA / "dim_estado.csv", index=False, encoding="utf-8")

    # conferência com os números do projeto (resultados/numeros.json)
    aval = fato[fato.faixa_atraso.notna() & fato.nota.notna()]
    print(f"pedidos: {len(fato):,} | faturamento: R$ {fato.valor_itens.sum():,.2f}")
    print(f"ticket médio (com frete): R$ {(fato.valor_itens.sum() + fato.frete.sum()) / len(fato):.2f}")
    print("nota por faixa:", aval.groupby("faixa_atraso").nota.mean().round(2).to_dict())
    print(f"% atrasados: {100 * (aval.dias_atraso > 0).mean():.1f}")
    print(f"clientes: {fato.cliente_id.nunique():,} | itens: {len(fato_itens):,}")


if __name__ == "__main__":
    main()
