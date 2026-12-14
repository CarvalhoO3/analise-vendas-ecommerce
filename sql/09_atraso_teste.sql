-- Base do teste estatístico do achado principal.
-- Para cada grupo de entrega guardo o tamanho, a média e a variância da nota
-- (uma nota por pedido) e quantos pedidos tiveram nota 1 ou 2. Com isso o
-- analise.py calcula o intervalo de 95% e o teste de diferença de médias.
-- Também conta quantos clientes RESPONDERAM a pesquisa antes da entrega. Pelo
-- dicionário da base, review_creation_date é o dia em que a pesquisa foi enviada
-- e review_answer_timestamp é o momento da resposta; por isso a comparação usa a
-- resposta contra o momento da entrega, com horário. As duas últimas colunas
-- repetem média e variância só para quem respondeu depois de receber.
WITH nota_por_pedido AS (
    SELECT order_id,
           AVG(review_score)          AS nota,
           MIN(review_answer_timestamp) AS primeira_resposta
    FROM reviews
    GROUP BY order_id
),
entregas AS (
    SELECT
        order_id,
        order_delivered_customer_date AS entrega,
        julianday(date(order_delivered_customer_date))
          - julianday(date(order_estimated_delivery_date)) AS dias_atraso
    FROM orders
    WHERE order_status = 'delivered'
      AND order_delivered_customer_date IS NOT NULL
      AND order_estimated_delivery_date IS NOT NULL
      AND order_purchase_timestamp >= '2017-01-01'
      AND order_purchase_timestamp <  '2018-09-01'
),
classificados AS (
    SELECT
        CASE WHEN e.dias_atraso <= 0 THEN 'no_prazo'
             WHEN e.dias_atraso <= 7 THEN 'atraso_1_a_7'
             ELSE 'atraso_8_ou_mais' END                        AS grupo,
        n.nota,
        CASE WHEN n.primeira_resposta < e.entrega
             THEN 1 ELSE 0 END                                  AS respondeu_antes
    FROM entregas e
    JOIN nota_por_pedido n ON n.order_id = e.order_id
)
SELECT
    grupo,
    COUNT(*)                                            AS pedidos,
    ROUND(AVG(nota), 6)                                 AS media,
    ROUND(AVG(nota * nota) - AVG(nota) * AVG(nota), 6)  AS variancia,
    SUM(CASE WHEN nota <= 2 THEN 1 ELSE 0 END)          AS notas_1_ou_2,
    SUM(respondeu_antes)                                AS respondeu_antes_da_entrega,
    ROUND(AVG(CASE WHEN respondeu_antes = 0 THEN nota END), 6) AS media_quem_respondeu_depois,
    ROUND(AVG(CASE WHEN respondeu_antes = 0 THEN nota * nota END)
          - AVG(CASE WHEN respondeu_antes = 0 THEN nota END)
          * AVG(CASE WHEN respondeu_antes = 0 THEN nota END), 6) AS variancia_quem_respondeu_depois
FROM classificados
GROUP BY grupo
ORDER BY MIN(CASE grupo WHEN 'no_prazo' THEN 1 WHEN 'atraso_1_a_7' THEN 2 ELSE 3 END);
