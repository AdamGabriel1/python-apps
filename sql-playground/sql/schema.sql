-- Esquema de exemplo: loja fictícia com clientes, produtos e pedidos.
PRAGMA foreign_keys = ON;

CREATE TABLE clientes (
    id        INTEGER PRIMARY KEY,
    nome      TEXT NOT NULL,
    cidade    TEXT NOT NULL,
    criado_em TEXT NOT NULL
);

CREATE TABLE produtos (
    id        INTEGER PRIMARY KEY,
    nome      TEXT NOT NULL,
    categoria TEXT NOT NULL,
    preco     REAL NOT NULL CHECK (preco >= 0)
);

CREATE TABLE pedidos (
    id         INTEGER PRIMARY KEY,
    cliente_id INTEGER NOT NULL REFERENCES clientes(id),
    data       TEXT NOT NULL,
    status     TEXT NOT NULL CHECK (status IN ('pendente', 'pago', 'cancelado'))
);

CREATE TABLE itens_pedido (
    pedido_id   INTEGER NOT NULL REFERENCES pedidos(id),
    produto_id  INTEGER NOT NULL REFERENCES produtos(id),
    quantidade  INTEGER NOT NULL CHECK (quantidade > 0),
    preco_unit  REAL NOT NULL,
    PRIMARY KEY (pedido_id, produto_id)
);
