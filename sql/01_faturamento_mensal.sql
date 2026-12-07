-- Pergunta: quanto a loja vendeu em cada mês?
-- Faturamento = soma do preço dos itens vendidos (sem o frete).
-- Ficam de fora os pedidos cancelados ou indisponíveis.
-- Período: jan/2017 a ago/2018. São os meses com dados completos:
-- 2016 tem poucos pedidos e set/out de 2018 estão cortados na base.
SELECT
    strftime('%Y-%m', o.order_purchase_timestamp) AS mes,
    COUNT(DISTINCT o.order_id)                     AS pedidos,
    ROUND(SUM(i.price), 2)                          AS faturamento
FROM orders o
JOIN order_items i ON i.order_id = o.order_id
WHERE o.order_status NOT IN ('canceled', 'unavailable')
  AND o.order_purchase_timestamp >= '2017-01-01'
  AND o.order_purchase_timestamp <  '2018-09-01'
GROUP BY mes
ORDER BY mes;
