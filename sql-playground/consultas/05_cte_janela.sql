-- CTE e função de janela: ranking de produtos por receita dentro da categoria.
WITH receita AS (
    SELECT pr.nome, pr.categoria,
           SUM(i.quantidade * i.preco_unit) AS total
    FROM itens_pedido i
    JOIN produtos pr ON pr.id = i.produto_id
    JOIN pedidos p ON p.id = i.pedido_id AND p.status = 'pago'
    GROUP BY pr.id
)
SELECT nome, categoria, total,
       RANK() OVER (PARTITION BY categoria ORDER BY total DESC) AS posicao
FROM receita
ORDER BY categoria, posicao;
