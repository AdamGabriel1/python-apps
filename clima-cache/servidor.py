"""API HTTP: GET /api/clima?cidade=Maués, GET /healthz.

Uso: python3 servidor.py [--porta 8000] [--host 127.0.0.1] [--ttl 600]
"""

import argparse
import json
import signal
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

from cache import TTLCache
from clima import ServicoClima


def criar_handler(servico: ServicoClima):
    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            url = urlparse(self.path)
            if url.path == "/healthz":
                return self._json(200, {"status": "ok"})
            if url.path != "/api/clima":
                return self._json(404, {"erro": "rota não encontrada"})
            cidade = parse_qs(url.query).get("cidade", [""])[0]
            try:
                return self._json(200, servico.clima_atual(cidade))
            except ValueError as e:
                return self._json(400, {"erro": str(e)})
            except LookupError as e:
                return self._json(404, {"erro": str(e)})
            except Exception:
                return self._json(502, {"erro": "falha ao consultar o serviço de clima"})

        def _json(self, status, corpo):
            dados = json.dumps(corpo, ensure_ascii=False).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(dados)))
            self.end_headers()
            self.wfile.write(dados)

        def log_message(self, fmt, *args):
            sys.stderr.write("%s - %s\n" % (self.address_string(), fmt % args))

    return Handler


def criar_servidor(host: str, porta: int, ttl: float, servico: ServicoClima = None) -> ThreadingHTTPServer:
    servico = servico or ServicoClima(TTLCache(ttl))
    return ThreadingHTTPServer((host, porta), criar_handler(servico))


def _interromper(_signum, _quadro):
    raise KeyboardInterrupt


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Clima atual por cidade, com cache.")
    ap.add_argument("--host", default="127.0.0.1", help="endereço de escuta (padrão 127.0.0.1)")
    ap.add_argument("--porta", type=int, default=8000, help="porta (padrão 8000)")
    ap.add_argument("--ttl", type=float, default=600, help="validade do cache em segundos (padrão 600)")
    args = ap.parse_args(argv)
    if args.ttl <= 0:
        ap.error("--ttl deve ser maior que zero")

    servidor = criar_servidor(args.host, args.porta, args.ttl)
    # SIGTERM encerra como Ctrl+C, para funcionar bem em systemd e containers.
    signal.signal(signal.SIGTERM, _interromper)
    print(f"clima-cache em http://{args.host}:{args.porta}/api/clima?cidade=Maués", file=sys.stderr)
    try:
        servidor.serve_forever()
    except KeyboardInterrupt:
        print("encerrando...", file=sys.stderr)
    finally:
        servidor.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
