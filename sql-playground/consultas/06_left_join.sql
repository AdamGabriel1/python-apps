-- LEFT JOIN: todos os clientes, com a quantidade de pedidos pagos de cada um.
-- Quem não tem pedido pago aparece com 0 (COUNT conta só linhas não nulas).
SELECT c.nome AS cliente,
       COUNT(p.id) AS pedidos_pagos
FROM clientes c
LEFT JOIN pedidos p ON p.cliente_id = c.id AND p.status = 'pago'
GROUP BY c.id
ORDER BY pedidos_pagos DESC, c.nome;
