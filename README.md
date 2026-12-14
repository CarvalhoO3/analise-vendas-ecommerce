# Vendas de um marketplace brasileiro: o que levar para a reunião comercial

Nos pedidos da Olist que chegaram no prazo, a nota média do cliente foi 4,28. Com 8 dias ou mais de atraso, caiu para 1,69, e as notas 1 ou 2 passaram de 9,5% para 79,4% dos pedidos. Foi o achado que eu poria no topo da pauta, entre 97.905 pedidos de jan/17 a ago/18 analisados com SQL, Python e Power BI.

O [painel interativo](https://carvalhoo3.github.io/analise-vendas-ecommerce/painel.html) traz os mesmos números, com filtro de período, busca de categorias, nota dia a dia de atraso e mapa dos estados.

![Painel de Power BI](powerbi/imagens/painel-powerbi.png)

## A resposta em uma página

Imaginei o pedido de um gestor comercial: "o que os dados de venda dizem sobre o nosso período?". Esta seria a página que eu entregaria.

<!-- CONCLUSOES:INICIO -->
1. Crescimento: o 1º semestre de 2018 faturou R$ 5,6 mi, 177,9% maior que o 1º semestre de 2017 (R$ 2,0 mi). O melhor mês foi nov/17 (mês da Black Friday), com R$ 1,0 mi.
2. Ticket médio: cada pedido custou em média R$ 160,19 ao cliente, e o frete representa 14,2% desse valor.
3. Categorias: a líder é Beleza saude, com 9,3% do faturamento. As 3 maiores somam 25,9%.
4. Atraso derruba a nota: pedidos que chegaram no prazo têm nota média 4,28; com 8 dias ou mais de atraso, 1,69. As notas 1 ou 2 sobem de 9,5% para 79,4%. 6,8% dos pedidos entregues e avaliados chegaram atrasados.
5. Concentração e recompra: SP responde por 41,9% dos pedidos e SP, RJ, MG somam 66,5%. Só 3,0% dos 94.707 clientes compraram mais de uma vez.
<!-- CONCLUSOES:FIM -->

Se a reunião só tivesse tempo para um ponto, eu levaria o 4. O atraso atinge poucos pedidos (6,8%), mas volta como nota baixa, e a nota cai já no primeiro dia: 3,73 com 1 dia de atraso e 2,68 com 3 dias ([`resultados/07_atraso_por_dia.csv`](resultados/07_atraso_por_dia.csv)).

A lista acima sai do `analise.py`, que grava o mesmo texto em `resultados/conclusoes.md` e `resultados/numeros.json`.

## Base usada

[Brazilian E-Commerce Public Dataset by Olist](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce), publicada pela Olist no Kaggle sob a licença [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/): uso com crédito, sem fins comerciais e com a mesma licença em obras derivadas. São cerca de 100 mil pedidos reais e anonimizados, de 2016 a 2018. Baixei os CSVs de uma cópia idêntica no GitHub, [spdrio/Brazilian-E-Commerce-Public-Dataset-by-Olist](https://github.com/spdrio/Brazilian-E-Commerce-Public-Dataset-by-Olist), e usei cinco tabelas: pedidos, itens, clientes, produtos e avaliações.

Fiquei com jan/2017 a ago/2018 porque são os meses completos: 2016 tem pouquíssimos pedidos e set/out de 2018 aparecem cortados na base. Pedidos cancelados ou indisponíveis ficam de fora.

## Como cheguei nos números

O script confere as tabelas antes de qualquer conta (linhas, chaves repetidas, campos vazios), carrega os CSVs num banco SQLite e roda 7 consultas comentadas em [`sql/`](sql/):

| Consulta | Responde |
|---|---|
| `01_faturamento_mensal.sql` | faturamento e pedidos por mês |
| `02_ticket_medio.sql` | ticket médio, com e sem frete |
| `03_top_categorias.sql` | faturamento de todas as categorias |
| `04_atraso_x_avaliacao.sql` | nota por faixa de atraso |
| `05_estados.sql` | pedidos e ticket dos 27 estados |
| `06_recompra.sql` | clientes com mais de um pedido |
| `07_atraso_por_dia.sql` | nota para cada dia de atraso, de 0 a 21 ou mais |

A consulta do atraso sustenta o ponto principal. Ela tira a média das avaliações por pedido numa CTE (alguns pedidos têm mais de uma) e usa uma função de janela para a fatia de cada faixa:

```sql
WITH nota_por_pedido AS (
    SELECT order_id, AVG(review_score) AS nota
    FROM reviews
    GROUP BY order_id
),
...
SELECT
    ...
    COUNT(*)                                                         AS pedidos,
    ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 1)               AS pct_pedidos,
    ROUND(AVG(n.nota), 2)                                            AS nota_media,
    ROUND(100.0 * AVG(CASE WHEN n.nota <= 2 THEN 1.0 ELSE 0 END), 1) AS pct_notas_1_ou_2
FROM entregas e
JOIN nota_por_pedido n ON n.order_id = e.order_id
GROUP BY ordem, faixa
```

Duas outras escolhas mexem no resultado. Para o ticket médio, somo os itens de cada pedido antes da média, porque um pedido pode ter vários itens. Para a recompra, conto pelo `customer_unique_id`: na base, cada pedido ganha um código de cliente novo, e contar por esse código esconderia quem voltou.

Os gráficos ficam em [`graficos/`](graficos/) (categorias e estados mostram os 10 maiores). O painel HTML era estático no primeiro commit; no segundo, passou a sair do `painel_modelo.html`, com os gráficos desenhados no navegador sem biblioteca externa. Sem JavaScript, ele mostra as imagens e as tabelas.

## O que estes números não dizem

- O crescimento de 177,9% parte do começo da operação: jan/17 teve 787 pedidos e jan/18, 7.187 ([`resultados/01_faturamento_mensal.csv`](resultados/01_faturamento_mensal.csv)). Parte da alta pode ser a própria plataforma crescendo, e esta base não separa isso.
- Faturamento e ticket medem coisas diferentes. O faturamento soma o preço dos itens, sem frete (R$ 13,4 mi); o ticket médio de R$ 160,19 é o que o cliente pagou, frete incluído.
- Atraso e nota baixa andam juntos, mas a base não diz o motivo de cada nota. Um pedido atrasado pode ter chegado também com defeito.
- A recompra de 3,0% vale para uma janela de 20 meses. Quem comprou pela primeira vez em ago/18 teve pouco tempo para voltar.
- 1,3% do faturamento vem de produtos sem categoria na base. Eles aparecem como `sem_categoria` em [`resultados/03_top_categorias.csv`](resultados/03_top_categorias.csv) para não sumirem da conta.

## Versão em Power BI

A pasta [`powerbi/`](powerbi/) tem o mesmo estudo salvo como projeto do Power BI (formato PBIP), em que modelo e relatório viram arquivos de texto. Dá para ler as medidas DAX no próprio GitHub, em [`fato_pedidos.tmdl`](powerbi/VendasOlist.SemanticModel/definition/tables/fato_pedidos.tmdl): Faturamento, Pedidos, Ticket Médio, % Frete, Nota Média, % Notas 1 ou 2, % Entregas Atrasadas, Clientes e % Recompra.

O modelo é uma estrela com `fato_pedidos` (um pedido por linha), `fato_itens` (um item por linha, com a categoria), `dim_calendario` (datas em DAX) e `dim_estado` (estado e região). O [`powerbi/preparar_tabelas.py`](powerbi/preparar_tabelas.py) monta essas tabelas com as mesmas regras das consultas SQL, e o Power Query lê os CSVs de `powerbi/dados/`, troca campo vazio por nulo e define os tipos. O relatório tem 5 indicadores, faturamento por mês, nota por faixa de atraso, faturamento por categoria, pedidos por estado e filtro de ano.

Conferi o Power BI contra o SQL: 97.905 pedidos, R$ 13,4 mi, ticket de R$ 160,19, nota 4,28 no prazo contra 1,69 com 8 dias ou mais de atraso e 6,8% de entregas atrasadas. Só a contagem de clientes difere (94.703 no Power BI, 94.707 no SQL), porque o modelo deixa de fora 4 clientes cujos pedidos não têm itens.

Para abrir, instale o Power BI Desktop (gratuito), abra `powerbi/VendasOlist.pbip` e clique em Atualizar. Os dados vêm deste repositório no GitHub; para usar arquivos locais, vá em *Transformar dados > Editar parâmetros* e troque `PastaDados` pelo caminho da pasta `powerbi\dados\` (com a barra no fim).

## Rodar de novo

Precisa de Python 3.9 ou mais novo, com pandas e matplotlib (`python -m pip install pandas matplotlib`). Baixe os CSVs para `dados/` (PowerShell, dentro da pasta do projeto):

```powershell
mkdir dados
$base = "https://raw.githubusercontent.com/spdrio/Brazilian-E-Commerce-Public-Dataset-by-Olist/master/files"
foreach ($f in "olist_orders_dataset.csv","olist_order_items_dataset.csv","olist_customers_dataset.csv","olist_products_dataset.csv","olist_order_reviews_dataset.csv") {
  curl.exe -L -o "dados\$f" "$base/$f"
}
```

Quem preferir a fonte oficial pode baixar o zip no Kaggle e pôr esses 5 arquivos em `dados/`. Depois:

```
python -I analise.py
```

Isso refaz `graficos/`, `resultados/` e `painel.html`. Se o `-I` der "No module named pandas", rode sem ele ou use um ambiente virtual.

Ferramentas: SQL (SQLite), Python, pandas, matplotlib, Power BI (Power Query, DAX, modelo estrela), HTML/CSS.
