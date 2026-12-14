-- Pergunta: a nota cai aos poucos ou de uma vez conforme o atraso cresce?
-- Mesma base da consulta 04 (pedidos entregues e avaliados, nota média
-- por pedido), agora dia a dia: 0 = chegou no prazo ou antes,
-- 1 a 20 = dias de atraso, 21 = 21 dias ou mais.
-- queda_vs_dia_anterior usa LAG para mostrar quanto a nota perde a cada dia a mais.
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
),
por_dia AS (
    SELECT
        CASE WHEN e.dias_atraso <= 0 THEN 0
             WHEN e.dias_atraso >= 21 THEN 21
             ELSE CAST(e.dias_atraso AS INTEGER) END                 AS dias,
        COUNT(*)                                                     AS pedidos,
        AVG(n.nota)                                                  AS nota,
        AVG(CASE WHEN n.nota <= 2 THEN 1.0 ELSE 0 END)               AS fatia_ruins
    FROM entregas e
    JOIN nota_por_pedido n ON n.order_id = e.order_id
    GROUP BY 1
)
SELECT
    dias,
    pedidos,
    ROUND(nota, 2)                                                   AS nota_media,
    ROUND(100.0 * fatia_ruins, 1)                                    AS pct_notas_1_ou_2,
    ROUND(nota - LAG(nota) OVER (ORDER BY dias), 2)                  AS queda_vs_dia_anterior
FROM por_dia
ORDER BY dias;
