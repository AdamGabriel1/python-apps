-- Subconsulta: produtos que nunca foram vendidos em pedidos pagos.
SELECT nome, preco
FROM produtos
WHERE id NOT IN (
    SELECT i.produto_id
    FROM itens_pedido i
    JOIN pedidos p ON p.id = i.pedido_id
    WHERE p.status = 'pago'
)
ORDER BY nome;
