-- Pergunta: de quais estados vêm mais pedidos, e quanto cada um gasta?
-- O estado é o do cliente que comprou.
-- participacao_pct é calculada sobre todos os estados.
-- Traz os 27 estados (o painel tem mapa e ranking); o gráfico PNG mostra os 10 maiores.
WITH valores AS (
    SELECT order_id, SUM(price + freight_value) AS valor
    FROM order_items
    GROUP BY order_id
),
pedidos AS (
    SELECT o.order_id, c.customer_state AS estado, v.valor
    FROM orders o
    JOIN customers c ON c.customer_id = o.customer_id
    JOIN valores v   ON v.order_id = o.order_id
    WHERE o.order_status NOT IN ('canceled', 'unavailable')
      AND o.order_purchase_timestamp >= '2017-01-01'
      AND o.order_purchase_timestamp <  '2018-09-01'
)
SELECT
    estado,
    COUNT(*)                                           AS pedidos,
    ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 1) AS participacao_pct,
    ROUND(AVG(valor), 2)                               AS ticket_medio
FROM pedidos
GROUP BY estado
ORDER BY pedidos DESC;
