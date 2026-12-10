# Análise de vendas de e-commerce com SQL, Python e Power BI

Projeto de portfólio de análise de dados com dados públicos de um marketplace brasileiro (Olist).

![Painel de Power BI](powerbi/imagens/painel-powerbi.png)

*Painel em Power BI (pasta [`powerbi/`](powerbi/)). Mais abaixo, a versão em Python e o painel em HTML.*

## Pergunta de negócio

Se eu fosse analista de dados dessa loja, o que eu levaria para a reunião do time comercial?

1. Quanto a loja vende por mês e se está crescendo.
2. Quanto o cliente gasta por pedido (ticket médio).
3. Quais categorias trazem mais dinheiro.
4. Se o atraso na entrega piora a avaliação do cliente.
5. De quais estados vêm os pedidos.
6. Quantos clientes voltam a comprar.

## Dados

- **Fonte:** [Brazilian E-Commerce Public Dataset by Olist](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce), publicado pela Olist no Kaggle. São cerca de 100 mil pedidos reais e anonimizados, feitos entre 2016 e 2018.
- **Licença:** [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/) (uso livre com crédito à fonte, sem fins comerciais, compartilhando do mesmo jeito).
- **Cópia usada para baixar:** os mesmos CSVs, espelhados no GitHub em [spdrio/Brazilian-E-Commerce-Public-Dataset-by-Olist](https://github.com/spdrio/Brazilian-E-Commerce-Public-Dataset-by-Olist).
- **Arquivos usados:** pedidos (`olist_orders_dataset.csv`), itens (`olist_order_items_dataset.csv`), clientes (`olist_customers_dataset.csv`), produtos (`olist_products_dataset.csv`) e avaliações (`olist_order_reviews_dataset.csv`).
- **Período analisado:** jan/2017 a ago/2018. Fiquei só com os meses completos: 2016 tem pouquíssimos pedidos e set/out de 2018 estão cortados na base.
- **Filtro:** pedidos cancelados ou indisponíveis ficam de fora.

## O que foi feito

1. **Conferência dos dados:** o script conta as linhas de cada tabela, procura chaves repetidas e campos vazios antes de qualquer conta.
2. **Banco SQLite:** os CSVs viram tabelas num banco SQLite, montado pelo Python (pandas).
3. **7 consultas SQL comentadas** na pasta [`sql/`](sql/):
   - `01_faturamento_mensal.sql`: faturamento e pedidos por mês
   - `02_ticket_medio.sql`: ticket médio, com e sem frete
   - `03_top_categorias.sql`: faturamento de todas as categorias, da maior para a menor
   - `04_atraso_x_avaliacao.sql`: atraso na entrega x nota da avaliação
   - `05_estados.sql`: pedidos e ticket médio dos 27 estados
   - `06_recompra.sql`: quantos clientes compraram mais de uma vez
   - `07_atraso_por_dia.sql`: nota média para cada dia de atraso (de 0 a 21 ou mais)
4. **Gráficos** em [`graficos/`](graficos/), feitos com matplotlib (categorias e estados mostram os 10 maiores).
5. **Painel interativo** de uma página: [`painel.html`](painel.html) ([ver online](https://carvalhoo3.github.io/analise-vendas-ecommerce/painel.html)). Os gráficos são desenhados no navegador a partir dos resultados das consultas, sem biblioteca externa: dá para trocar faturamento por pedidos e escolher o período, buscar e ordenar categorias, ver a nota dia a dia de atraso e clicar nos estados de um mapa. Sem JavaScript, a página mostra as imagens e as tabelas. O `analise.py` monta o painel a partir do modelo `painel_modelo.html`.
6. Os resultados de cada consulta ficam em CSV na pasta `resultados/`.

Alguns cuidados nas contas:
- Um pedido pode ter vários itens. Para o ticket médio, somo os itens de cada pedido antes de tirar a média.
- Na base, cada pedido gera um código de cliente novo. Para a recompra, uso o código único da pessoa (`customer_unique_id`).
- Alguns pedidos têm mais de uma avaliação. Uso a média por pedido, para cada pedido contar uma vez só.

## Conclusões

Números gerados pelo `analise.py` (também em `resultados/conclusoes.md`):

<!-- CONCLUSOES:INICIO -->
1. Crescimento: o 1º semestre de 2018 faturou R$ 5,6 mi, 177,9% maior que o 1º semestre de 2017 (R$ 2,0 mi). O melhor mês foi nov/17 (mês da Black Friday), com R$ 1,0 mi.
2. Ticket médio: cada pedido custou em média R$ 160,19 ao cliente, e o frete representa 14,2% desse valor.
3. Categorias: a líder é Beleza saude, com 9,3% do faturamento. As 3 maiores somam 25,9%.
4. Atraso derruba a nota: pedidos que chegaram no prazo têm nota média 4,28; com 8 dias ou mais de atraso, 1,69. As notas 1 ou 2 sobem de 9,5% para 79,4%. 6,8% dos pedidos entregues e avaliados chegaram atrasados.
5. Concentração e recompra: SP responde por 41,9% dos pedidos e SP, RJ, MG somam 66,5%. Só 3,0% dos 94.707 clientes compraram mais de uma vez.
<!-- CONCLUSOES:FIM -->

## Painel em Power BI

A pasta [`powerbi/`](powerbi/) tem o mesmo estudo montado em Power BI, salvo como projeto do Power BI (formato PBIP). Nesse formato o modelo e o relatório viram arquivos de texto, então dá para ler as medidas DAX e as tabelas direto aqui no GitHub.

- **Modelo estrela:** `fato_pedidos` (um pedido por linha), `fato_itens` (um item por linha, com a categoria), `dim_calendario` (tabela de datas em DAX) e `dim_estado` (estado e região).
- **Preparação:** [`powerbi/preparar_tabelas.py`](powerbi/preparar_tabelas.py) gera as tabelas a partir dos CSVs da Olist, com as mesmas regras das consultas SQL (jan/17 a ago/18, sem pedidos cancelados ou indisponíveis).
- **Power Query:** lê os CSVs de `powerbi/dados/`, troca campo vazio por nulo e define os tipos.
- **Medidas DAX** (em [`fato_pedidos.tmdl`](powerbi/VendasOlist.SemanticModel/definition/tables/fato_pedidos.tmdl)): Faturamento, Pedidos, Ticket Médio, % Frete, Nota Média, % Notas 1 ou 2, % Entregas Atrasadas, Clientes e % Recompra.
- **Relatório:** 5 indicadores, faturamento por mês, nota por faixa de atraso, faturamento por categoria, pedidos por estado e filtro de ano.

Os números do painel batem com os das consultas SQL: 97.905 pedidos, R$ 13,4 mi, ticket médio de R$ 160,19, nota 4,28 no prazo contra 1,69 com 8 dias ou mais de atraso e 6,8% de entregas atrasadas. A única diferença é a contagem de clientes (94.703 no painel, 94.707 no SQL), porque o painel deixa de fora 4 clientes cujos pedidos não têm itens.

**Para abrir:** instale o Power BI Desktop (gratuito), abra `powerbi/VendasOlist.pbip` e clique em **Atualizar**. Por padrão os dados vêm direto deste repositório no GitHub. Para usar os arquivos do seu computador, vá em *Transformar dados > Editar parâmetros* e troque `PastaDados` pelo caminho da pasta `powerbi\dados\` (com a barra no fim).

## Como rodar

Precisa de Python 3.9 ou mais novo, com pandas e matplotlib:

```
python -m pip install pandas matplotlib
```

O `-I` nos comandos abaixo faz o Python ignorar pacotes instalados só para o seu usuário. Se aparecer "No module named pandas", instale num ambiente virtual (`python -m venv .venv`, ative e rode o pip de novo) ou rode sem o `-I`.

Baixe os CSVs para a pasta `dados/` (PowerShell, dentro da pasta do projeto):

```powershell
mkdir dados
$base = "https://raw.githubusercontent.com/spdrio/Brazilian-E-Commerce-Public-Dataset-by-Olist/master/files"
foreach ($f in "olist_orders_dataset.csv","olist_order_items_dataset.csv","olist_customers_dataset.csv","olist_products_dataset.csv","olist_order_reviews_dataset.csv") {
  curl.exe -L -o "dados\$f" "$base/$f"
}
```

Se preferir a fonte oficial, baixe o zip no Kaggle e coloque esses 5 arquivos em `dados/`.

Depois rode:

```
python -I analise.py
```

O comando gera `graficos/`, `resultados/` e `painel.html`.

## Ferramentas

SQL (SQLite), Python, pandas, matplotlib, Power BI (Power Query, DAX, modelo estrela), HTML/CSS.
