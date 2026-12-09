"""gastos-casa: controle de gastos da casa, com API e interface web locais.

  python3 main.py                       # http://127.0.0.1:8000, banco gastos.db
  python3 main.py --porta 8080 --banco ~/gastos.db
"""

import argparse

from app.db import conectar
from app.servico import Servico
from app.web import criar_servidor


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Controle de gastos da casa.")
    ap.add_argument("--porta", type=int, default=8000, help="porta (padrão 8000)")
    ap.add_argument("--banco", default="gastos.db", help="arquivo SQLite (padrão gastos.db)")
    args = ap.parse_args(argv)

    servico = Servico(conectar(args.banco))
    servidor = criar_servidor(servico, args.porta)
    print(f"gastos-casa em http://127.0.0.1:{args.porta} (banco {args.banco})")
    try:
        servidor.serve_forever()
    except KeyboardInterrupt:
        print("encerrando...")
    finally:
        servidor.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
