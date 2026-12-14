# Late deliveries and customer ratings in a Brazilian marketplace

*[Versão em português](README.md)*

I wrote this as a one-page brief for a sales manager. The question at the top of the agenda: how much lower is the review score on orders that arrive late?

Across 89,672 Olist orders delivered on time, the average rating was 4.28 out of 5. Across the 2,860 orders that arrived 8 or more days late, it was 1.69. That is **2.59 points lower, with a 95% confidence interval of 2.54 to 2.63** (Welch test, p below 0.001). Ratings of 1 or 2 go from 9.5% to 79.4% of orders.

There is a catch I only found after the first version was public: in 2,783 of those 2,860 orders, the customer answered the survey before the order arrived. Only 77 orders in the 8+ group were answered after delivery, too few for a firm comparison, so the comparison with the product in hand is only made for orders 1 to 7 days late: counting only customers who answered after receiving the product, those orders score 0.56 points below on-time orders (95% CI 0.50 to 0.63).

The data covers 97,905 real, anonymized Olist orders from Jan 2017 to Aug 2018, published on Kaggle. The [interactive dashboard](https://carvalhoo3.github.io/analise-vendas-ecommerce/painel.html) (in Portuguese) shows the same numbers with filters, a day-by-day delay chart and a tile map of the states.

![Power BI report](powerbi/imagens/painel-powerbi.png)

## How I tested the gap

| Comparison of average rating | Difference | 95% interval |
|---|---|---|
| 8+ days late vs on time | 2.59 points lower | 2.54 to 2.63 |
| Any delay (1+ days) vs on time | 2.02 points lower | 1.99 to 2.06 |
| Any delay, compared within the same state | 2.01 points lower | not computed |
| 1 to 7 days late, only surveys answered after delivery | 0.56 points lower | 0.50 to 0.63 |

Chance: each group has thousands of orders, so I used Welch's test for a difference in means with the normal approximation. Every p-value in the table is below 0.001. The share of 1 or 2 ratings has Wilson intervals of 9.3% to 9.7% (on time) and 77.8% to 80.8% (8+ days late).

Geography: states with more delays (21.5% of orders in Alagoas against 4.5% in São Paulo) could rate lower for other reasons. I compared each state with itself and averaged the gaps, weighted by late orders. The result, 2.01 points, is almost the same as the overall 2.02, and the rating dropped in 26 of the 27 states. The exception is Amapá, with 2 late orders.

Review timing: according to the Kaggle description, Olist sends the survey when the order arrives or when the promised date passes. In the data dictionary, `review_creation_date` is the day the survey was sent and `review_answer_timestamp` is when the customer answered. Comparing the answer time with the delivery time showed that in 2,783 of 2,860 orders in the 8+ days group, and 49.6% of the 1 to 7 days group, the customer answered before delivery. So the 1.69 rating describes customers who were still waiting. Among the 1,850 orders 1 to 7 days late that were answered after delivery, the average was 3.72, against 4.28 for on-time orders also answered after delivery. That group was selected by answer date, without randomization, and may differ from the other customers, so the 0.56 gap describes this subgroup.

All of this is in [`resultados/estatistica_atraso.csv`](resultados/estatistica_atraso.csv), produced by `analise.py`.

## The SQL

Nine commented queries in [`sql/`](sql/) run on SQLite. [`08_atraso_mesmo_estado.sql`](sql/08_atraso_mesmo_estado.sql) builds a per-state summary in a CTE and then uses two window functions on it: `SUM(...) OVER ()` for each state's weight among late orders and `RANK() OVER (...)` to rank states by delay rate. [`07_atraso_por_dia.sql`](sql/07_atraso_por_dia.sql) uses `LAG` to show how much the rating drops with each extra day. [`09_atraso_teste.sql`](sql/09_atraso_teste.sql) returns count, mean and variance per group, plus how many surveys were answered before delivery, which is all the Python side needs for the test.

## Other findings for the meeting

- The first half of 2018 billed R$ 5.6 million in products, 177.9% more than the first half of 2017 (R$ 2.0 million). Part of that may be the platform itself growing: Jan 2017 had 787 orders and Jan 2018 had 7,187.
- The average order cost the customer R$ 160.19, and 14.2% of that was shipping.
- The top category (beleza_saude, health and beauty) made 9.3% of product revenue; the top 3 made 25.9%.
- São Paulo placed 41.9% of the orders. Only 3.0% of the 94,707 customers ordered more than once in the 20-month window.

## Decisions and limits

I kept Jan 2017 to Aug 2018 because those are the complete months, and dropped canceled or unavailable orders. Some orders have more than one review, so I averaged them per order first. Repeat purchases are counted by `customer_unique_id`, since the dataset creates a new customer id for every order. I wrote the Welch and Wilson formulas in a few lines of Python rather than adding SciPy for two calculations.

What did not work, twice: my first published version presented 4.28 vs 1.69 as the effect of delays on satisfaction with the purchase. In the second, I compared `review_creation_date` with the delivery date and wrote that 2,859 of 2,860 customers reviewed before delivery. That column is the day the survey was sent, and Olist sends it on the promised date when an order is late, so the count was close to automatic. I redid it with `review_answer_timestamp`: the caveat holds (2,783 of 2,860 answered before delivery), and the after-delivery gap went from 0.77 to 0.56 points. I kept the 1.69, because it measures something real (how waiting customers react), and kept the after-delivery comparison next to it.

The rating is an ordinal 1 to 5 scale, and averaging it is a simplification. The data does not say why each customer gave each score, so a late order may also have arrived damaged. Next, I would fit an ordinal regression with delay, state, category and shipping cost together, since the state comparison controls for the state only.

A Power BI version (PBIP project with a star schema and DAX measures) lives in [`powerbi/`](powerbi/) and matches the SQL totals.

## Run it

Python 3.9+ with pandas, matplotlib and Pillow. Put the five Olist CSVs (orders, order items, customers, products, reviews) in `dados/`, from Kaggle or the mirror listed in the Portuguese README, then run `python -I analise.py`. It rebuilds `graficos/`, `resultados/` and `painel.html`.

## Source and licenses

Data: [Brazilian E-Commerce Public Dataset by Olist](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce) on Kaggle, licensed [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/) (attribution, non-commercial, share-alike). Raw CSVs are not in the repository. The derived files that are (`resultados/`, `powerbi/dados/`, `graficos/`) follow the same license. The code is under the [MIT license](LICENSE).
