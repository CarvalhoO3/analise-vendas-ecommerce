-- Pergunta: quantos clientes voltam a comprar?
-- Na base, cada pedido gera um customer_id novo. A pessoa de verdade
-- é o customer_unique_id, então é por ele que conto os pedidos.
-- Mesmo filtro de status e período das outras consultas.
WITH pedidos_por_cliente AS (
    SELECT
        c.customer_unique_id,
        COUNT(DISTINCT o.order_id) AS pedidos
    FROM orders o
    JOIN customers c ON c.customer_id = o.customer_id
    WHERE o.order_status NOT IN ('canceled', 'unavailable')
      AND o.order_purchase_timestamp >= '2017-01-01'
      AND o.order_purchase_timestamp <  '2018-09-01'
    GROUP BY c.customer_unique_id
)
SELECT
    CASE WHEN pedidos = 1 THEN '1 pedido'
         WHEN pedidos = 2 THEN '2 pedidos'
         ELSE '3 pedidos ou mais' END                  AS grupo,
    COUNT(*)                                           AS clientes,
    ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 2) AS pct_clientes
FROM pedidos_por_cliente
GROUP BY grupo
ORDER BY MIN(pedidos);
