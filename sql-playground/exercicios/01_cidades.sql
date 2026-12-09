SELECT c.cidade, COUNT(p.id) AS pedidos
FROM clientes c
LEFT JOIN pedidos p ON p.cliente_id = c.id
GROUP BY c.cidade
ORDER BY pedidos DESC;
