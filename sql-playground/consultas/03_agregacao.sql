-- GROUP BY e HAVING: faturamento por cliente, só pedidos pagos,
-- e apenas clientes com faturamento acima de 100.
SELECT c.nome AS cliente,
       ROUND(SUM(i.quantidade * i.preco_unit), 2) AS total
FROM clientes c
JOIN pedidos p ON p.cliente_id = c.id AND p.status = 'pago'
JOIN itens_pedido i ON i.pedido_id = p.id
GROUP BY c.id
HAVING total > 100
ORDER BY total DESC;
