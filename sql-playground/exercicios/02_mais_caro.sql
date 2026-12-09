SELECT p.categoria, p.nome, p.preco
FROM produtos p
WHERE p.preco = (
    SELECT MAX(q.preco) FROM produtos q WHERE q.categoria = p.categoria
);
