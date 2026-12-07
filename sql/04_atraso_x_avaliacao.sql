-- Pergunta: entregar atrasado piora a nota que o cliente dá?
-- Atraso = dia em que chegou menos o dia prometido na compra.
-- Zero ou negativo = chegou no prazo (ou antes).
-- Alguns pedidos têm mais de uma avaliação: uso a média por pedido
-- para cada pedido contar uma vez só.
-- Só pedidos entregues, com data de entrega e com avaliação.
WITH nota_por_pedido AS (
    SELECT order_id, AVG(review_score) AS nota
    FROM reviews
    GROUP BY order_id
),
entregas AS (
    SELECT
        order_id,
        julianday(date(order_delivered_customer_date))
          - julianday(date(order_estimated_delivery_date)) AS dias_atraso
    FROM orders
    WHERE order_status = 'delivered'
      AND order_delivered_customer_date IS NOT NULL
      AND order_estimated_delivery_date IS NOT NULL
      AND order_purchase_timestamp >= '2017-01-01'
      AND order_purchase_timestamp <  '2018-09-01'
)
SELECT
    CASE WHEN e.dias_atraso <= 0 THEN 1
         WHEN e.dias_atraso <= 7 THEN 2
         ELSE 3 END                                                  AS ordem,
    CASE WHEN e.dias_atraso <= 0 THEN 'No prazo'
         WHEN e.dias_atraso <= 7 THEN 'Atraso de 1 a 7 dias'
         ELSE 'Atraso de 8 dias ou mais' END                         AS faixa,
    COUNT(*)                                                         AS pedidos,
    ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 1)               AS pct_pedidos,
    ROUND(AVG(n.nota), 2)                                            AS nota_media,
    ROUND(100.0 * AVG(CASE WHEN n.nota <= 2 THEN 1.0 ELSE 0 END), 1) AS pct_notas_1_ou_2
FROM entregas e
JOIN nota_por_pedido n ON n.order_id = e.order_id
GROUP BY ordem, faixa
ORDER BY ordem;
