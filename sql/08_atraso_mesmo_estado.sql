-- Pergunta: a nota ainda cai com o atraso quando comparo pedidos do mesmo estado?
-- Estados do Norte e Nordeste têm mais atraso e podem ter nota diferente por
-- outros motivos. Aqui cada estado é comparado com ele mesmo: nota de quem
-- recebeu no prazo contra nota de quem recebeu com atraso (1 dia ou mais).
-- peso_pct = fatia do estado entre os pedidos atrasados; o analise.py usa esse
-- peso para tirar a média das diferenças.
-- Mesma base das consultas 04 e 07 (entregues, com data e avaliação).
WITH nota_por_pedido AS (
    SELECT order_id, AVG(review_score) AS nota
    FROM reviews
    GROUP BY order_id
),
entregas AS (
    SELECT
        o.order_id,
        c.customer_state AS estado,
        julianday(date(o.order_delivered_customer_date))
          - julianday(date(o.order_estimated_delivery_date)) AS dias_atraso
    FROM orders o
    JOIN customers c ON c.customer_id = o.customer_id
    WHERE o.order_status = 'delivered'
      AND o.order_delivered_customer_date IS NOT NULL
      AND o.order_estimated_delivery_date IS NOT NULL
      AND o.order_purchase_timestamp >= '2017-01-01'
      AND o.order_purchase_timestamp <  '2018-09-01'
),
por_estado AS (
    SELECT
        e.estado,
        SUM(CASE WHEN e.dias_atraso <= 0 THEN 1 ELSE 0 END)      AS pedidos_no_prazo,
        SUM(CASE WHEN e.dias_atraso >  0 THEN 1 ELSE 0 END)      AS pedidos_atrasados,
        AVG(CASE WHEN e.dias_atraso <= 0 THEN n.nota END)        AS nota_no_prazo,
        AVG(CASE WHEN e.dias_atraso >  0 THEN n.nota END)        AS nota_atrasados
    FROM entregas e
    JOIN nota_por_pedido n ON n.order_id = e.order_id
    GROUP BY e.estado
)
SELECT
    estado,
    pedidos_no_prazo,
    pedidos_atrasados,
    ROUND(100.0 * pedidos_atrasados
          / (pedidos_no_prazo + pedidos_atrasados), 1)               AS pct_atrasados,
    ROUND(nota_no_prazo, 2)                                          AS nota_no_prazo,
    ROUND(nota_atrasados, 2)                                         AS nota_atrasados,
    ROUND(nota_atrasados - nota_no_prazo, 4)                         AS diferenca,
    ROUND(100.0 * pedidos_atrasados / SUM(pedidos_atrasados) OVER (), 2) AS peso_pct,
    RANK() OVER (ORDER BY pedidos_atrasados * 1.0
                 / (pedidos_no_prazo + pedidos_atrasados) DESC)      AS posicao_em_atraso
FROM por_estado
ORDER BY pedidos_atrasados DESC;
