-- Dados fictícios para estudo.
INSERT INTO clientes (id, nome, cidade, criado_em) VALUES
  (1, 'Ana Souza', 'Maués', '2025-01-10'),
  (2, 'Bruno Lima', 'Manaus', '2025-02-14'),
  (3, 'Carla Dias', 'Maués', '2025-03-03'),
  (4, 'Diego Melo', 'Parintins', '2025-04-21');

INSERT INTO produtos (id, nome, categoria, preco) VALUES
  (1, 'Guaraná em pó 100g', 'alimentos', 12.50),
  (2, 'Café torrado 500g', 'alimentos', 18.00),
  (3, 'Caneca', 'utilidades', 25.00),
  (4, 'Mochila', 'acessórios', 120.00),
  (5, 'Chaveiro', 'utilidades', 8.00);

INSERT INTO pedidos (id, cliente_id, data, status) VALUES
  (1, 1, '2025-05-01', 'pago'),
  (2, 1, '2025-06-15', 'pago'),
  (3, 2, '2025-06-20', 'cancelado'),
  (4, 3, '2025-07-02', 'pago'),
  (5, 4, '2025-07-09', 'pendente');

INSERT INTO itens_pedido (pedido_id, produto_id, quantidade, preco_unit) VALUES
  (1, 1, 2, 12.50),
  (1, 3, 1, 25.00),
  (2, 4, 1, 120.00),
  (3, 2, 3, 18.00),
  (4, 1, 5, 12.50),
  (4, 2, 1, 18.00),
  (5, 4, 1, 120.00);
