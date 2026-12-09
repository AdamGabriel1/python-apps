"""SQL Playground: banco de exemplo, exercícios com correção automática e ambiente interativo.

  python3 playground.py ensaio                    # prompt sobre o banco de exemplo
  python3 playground.py exercicios                # lista os exercícios
  python3 playground.py exercicio 01 "SELECT ..."  # confere sua resposta com o gabarito
  python3 playground.py consultas                 # roda as consultas comentadas
"""

import argparse
import sqlite3
import sys
from collections import Counter
from pathlib import Path

RAIZ = Path(__file__).resolve().parent


def criar_banco(caminho: str = ":memory:") -> sqlite3.Connection:
    con = sqlite3.connect(caminho)
    con.executescript((RAIZ / "sql" / "schema.sql").read_text(encoding="utf-8"))
    con.executescript((RAIZ / "sql" / "seed.sql").read_text(encoding="utf-8"))
    return con


def executar(con: sqlite3.Connection, sql: str):
    """Executa uma consulta e devolve (colunas, linhas)."""
    cur = con.execute(sql)
    colunas = [d[0] for d in cur.description] if cur.description else []
    return colunas, cur.fetchall()


def listar_exercicios() -> list[tuple[str, str]]:
    """(número, enunciado) de cada exercício, em ordem."""
    out = []
    for md in sorted((RAIZ / "exercicios").glob("*.md")):
        numero = md.name.split("_", 1)[0]
        out.append((numero, md.read_text(encoding="utf-8").splitlines()[0].lstrip("# ").strip()))
    return out


def _normalizar(linhas):
    """Arredonda decimais para comparar 18.0 com 18 e 18.001 com 18.00."""
    def norm(v):
        return round(v, 2) if isinstance(v, float) else v
    return Counter(tuple(norm(v) for v in linha) for linha in linhas)


def verificar(con: sqlite3.Connection, numero: str, resposta: str) -> tuple[bool, str]:
    """Compara a resposta do aluno com o gabarito, ignorando a ordem das linhas.
    Devolve (acertou, mensagem)."""
    arquivos = sorted((RAIZ / "exercicios").glob(f"{numero}_*.sql"))
    if not arquivos:
        return False, f"exercício {numero} não existe"
    _, esperado = executar(con, arquivos[0].read_text(encoding="utf-8"))
    try:
        colunas_aluno, obtido = executar(con, resposta)
    except sqlite3.Error as e:
        return False, f"sua consulta não roda: {e}"
    if len(obtido) != len(esperado) or _normalizar(obtido) != _normalizar(esperado):
        return False, f"resultado diferente: {len(obtido)} linha(s), eram esperadas {len(esperado)}"
    if colunas_aluno and len(colunas_aluno) != len(executar(con, arquivos[0].read_text(encoding="utf-8"))[0]):
        return False, "número de colunas diferente do esperado"
    return True, "correto!"


def ensaio(con: sqlite3.Connection) -> None:
    print("SQL Playground. Comandos: .tabelas, .esquema <tabela>, .plano <SQL>, sair")
    for linha in sys.stdin:
        sql = linha.strip()
        if not sql:
            continue
        if sql.lower() == "sair":
            break
        try:
            if sql == ".tabelas":
                print(", ".join(r[0] for r in con.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name")))
            elif sql.startswith(".esquema"):
                tabela = sql[len(".esquema"):].strip()
                print(con.execute("SELECT sql FROM sqlite_master WHERE name = ?", (tabela,)).fetchone()[0])
            elif sql.startswith(".plano "):
                for r in con.execute("EXPLAIN QUERY PLAN " + sql[len(".plano "):]):
                    print("  " * 0, r[-1])
            else:
                colunas, linhas = executar(con, sql)
                if colunas:
                    print(" | ".join(colunas))
                for l in linhas:
                    print(" | ".join(str(v) for v in l))
                print(f"({len(linhas)} linha(s))")
        except sqlite3.Error as e:
            print(f"erro: {e}")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Estude SQL com um banco de exemplo.")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("ensaio", help="prompt interativo")
    sub.add_parser("exercicios", help="lista os exercícios")
    sub.add_parser("consultas", help="roda as consultas comentadas")
    ex = sub.add_parser("exercicio", help="confere sua resposta")
    ex.add_argument("numero")
    ex.add_argument("sql", nargs="+")
    args = ap.parse_args(argv)

    con = criar_banco()
    if args.cmd == "ensaio":
        ensaio(con)
    elif args.cmd == "exercicios":
        for numero, enunciado in listar_exercicios():
            print(f"{numero}  {enunciado}")
    elif args.cmd == "consultas":
        for arq in sorted((RAIZ / "consultas").glob("*.sql")):
            colunas, linhas = executar(con, arq.read_text(encoding="utf-8"))
            print(f"\n== {arq.name} ==\n" + " | ".join(colunas))
            for l in linhas:
                print(" | ".join(str(v) for v in l))
    else:
        acertou, msg = verificar(con, args.numero, " ".join(args.sql))
        print(("✔ " if acertou else "✘ ") + msg)
        return 0 if acertou else 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
