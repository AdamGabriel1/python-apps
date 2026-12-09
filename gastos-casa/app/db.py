"""Acesso ao SQLite: categorias com meta mensal e despesas."""

import sqlite3

ESQUEMA = """
CREATE TABLE IF NOT EXISTS categorias (
    id     INTEGER PRIMARY KEY,
    nome   TEXT NOT NULL UNIQUE,
    meta   REAL NOT NULL DEFAULT 0 CHECK (meta >= 0)
);
CREATE TABLE IF NOT EXISTS despesas (
    id           INTEGER PRIMARY KEY,
    categoria_id INTEGER NOT NULL REFERENCES categorias(id) ON DELETE CASCADE,
    descricao    TEXT NOT NULL,
    valor        REAL NOT NULL CHECK (valor > 0),
    data         TEXT NOT NULL CHECK (data GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]')
);
"""


def conectar(caminho: str = ":memory:") -> sqlite3.Connection:
    con = sqlite3.connect(caminho, check_same_thread=False)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA foreign_keys = ON")
    con.executescript(ESQUEMA)
    return con
