-- Pergunta: quais categorias de produto trazem mais dinheiro?
-- Junto itens, pedidos e produtos. Produto sem categoria vira 'sem_categoria'
-- para não sumir da conta.
-- participacao_pct = fatia da categoria no faturamento total do período.
-- Traz todas as categorias (o painel tem busca); o gráfico PNG mostra as 10 maiores.
WITH vendas AS (
    SELECT
        COALESCE(p.product_category_name, 'sem_categoria') AS categoria,
        i.order_id,
        i.price
    FROM order_items i
    JOIN orders o        ON o.order_id = i.order_id
    LEFT JOIN products p ON p.product_id = i.product_id
    WHERE o.order_status NOT IN ('canceled', 'unavailable')
      AND o.order_purchase_timestamp >= '2017-01-01'
      AND o.order_purchase_timestamp <  '2018-09-01'
)
SELECT
    categoria,
    COUNT(DISTINCT order_id)                                     AS pedidos,
    ROUND(SUM(price), 2)                                         AS faturamento,
    ROUND(100.0 * SUM(price) / (SELECT SUM(price) FROM vendas), 1) AS participacao_pct
FROM vendas
GROUP BY categoria
ORDER BY faturamento DESC;
