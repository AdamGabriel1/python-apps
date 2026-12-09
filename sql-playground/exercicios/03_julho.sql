SELECT DISTINCT c.nome
FROM clientes c
JOIN pedidos p ON p.cliente_id = c.id
WHERE strftime('%Y-%m', p.data) = '2025-07';
