-- CTE recursiva: gera os meses de 2025 e mostra o faturamento pago de cada um (zero se não houve).
WITH RECURSIVE meses(mes) AS (
    SELECT '2025-01'
    UNION ALL
    SELECT strftime('%Y-%m', date(mes || '-01', '+1 month'))
    FROM meses
    WHERE mes < '2025-12'
)
SELECT m.mes,
       ROUND(COALESCE(SUM(i.quantidade * i.preco_unit), 0), 2) AS faturamento
FROM meses m
LEFT JOIN pedidos p ON strftime('%Y-%m', p.data) = m.mes AND p.status = 'pago'
LEFT JOIN itens_pedido i ON i.pedido_id = p.id
GROUP BY m.mes
ORDER BY m.mes;
