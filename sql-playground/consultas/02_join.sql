-- JOIN: pedidos com o nome do cliente.
SELECT p.id AS pedido, c.nome AS cliente, p.data, p.status
FROM pedidos p
JOIN clientes c ON c.id = p.cliente_id
ORDER BY p.data;
