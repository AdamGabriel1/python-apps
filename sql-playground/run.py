"""Cria um banco SQLite em memória com o esquema e os dados de exemplo
e executa cada consulta de consultas/ na ordem do nome do arquivo."""

import sqlite3
import sys
from pathlib import Path

RAIZ = Path(__file__).parent


def criar_banco(caminho: str = ":memory:") -> sqlite3.Connection:
    con = sqlite3.connect(caminho)
    con.executescript((RAIZ / "sql" / "schema.sql").read_text(encoding="utf-8"))
    con.executescript((RAIZ / "sql" / "seed.sql").read_text(encoding="utf-8"))
    return con


def executar_consultas(con: sqlite3.Connection):
    for arquivo in sorted((RAIZ / "consultas").glob("*.sql")):
        sql = arquivo.read_text(encoding="utf-8")
        linhas = con.execute(sql).fetchall()
        colunas = [d[0] for d in con.execute(sql).description]
        yield arquivo.name, colunas, linhas


def main() -> int:
    con = criar_banco()
    for nome, colunas, linhas in executar_consultas(con):
        print(f"\n== {nome} ==")
        print(" | ".join(colunas))
        for linha in linhas:
            print(" | ".join(str(v) for v in linha))
    return 0


if __name__ == "__main__":
    sys.exit(main())
