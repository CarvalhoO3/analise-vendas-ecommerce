-- Pergunta: quanto o cliente gasta, em média, por pedido?
-- Primeiro somo os itens de cada pedido (um pedido pode ter vários itens),
-- depois tiro a média entre os pedidos.
-- Ticket médio = produtos + frete, que é o que o cliente paga.
-- Mesmo filtro de status e período da consulta 01.
WITH por_pedido AS (
    SELECT
        o.order_id,
        SUM(i.price)         AS valor_produtos,
        SUM(i.freight_value) AS valor_frete
    FROM orders o
    JOIN order_items i ON i.order_id = o.order_id
    WHERE o.order_status NOT IN ('canceled', 'unavailable')
      AND o.order_purchase_timestamp >= '2017-01-01'
      AND o.order_purchase_timestamp <  '2018-09-01'
    GROUP BY o.order_id
)
SELECT
    COUNT(*)                                          AS pedidos,
    ROUND(SUM(valor_produtos + valor_frete), 2)       AS valor_total,
    ROUND(AVG(valor_produtos + valor_frete), 2)       AS ticket_medio,
    ROUND(AVG(valor_produtos), 2)                     AS ticket_medio_sem_frete,
    ROUND(AVG(valor_frete), 2)                        AS frete_medio,
    ROUND(100.0 * SUM(valor_frete)
          / SUM(valor_produtos + valor_frete), 1)     AS frete_pct_do_total
FROM por_pedido;
