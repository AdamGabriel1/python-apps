"""API HTTP (biblioteca padrão) e entrega do frontend estático."""

import json
import mimetypes
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

from .servico import Conflito, ValidationError

PUBLIC = Path(__file__).resolve().parent.parent / "public"


def criar_handler(servico, lock):
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *_):
            pass

        def _enviar(self, status, corpo, tipo="application/json; charset=utf-8"):
            dados = corpo if isinstance(corpo, bytes) else json.dumps(corpo, ensure_ascii=False).encode()
            self.send_response(status)
            self.send_header("Content-Type", tipo)
            self.send_header("Content-Length", str(len(dados)))
            self.end_headers()
            self.wfile.write(dados)

        def _erro(self, status, msg):
            self._enviar(status, {"erro": msg})

        def _corpo(self):
            tam = int(self.headers.get("Content-Length") or 0)
            if tam > 1 << 16:
                raise ValidationError("corpo grande demais")
            try:
                return json.loads(self.rfile.read(tam) or b"{}")
            except json.JSONDecodeError as e:
                raise ValidationError("JSON inválido") from e

        def do_GET(self):
            url = urlparse(self.path)
            q = parse_qs(url.query)
            try:
                if url.path == "/api/categorias":
                    with lock:
                        return self._enviar(200, servico.listar_categorias())
                if url.path == "/api/resumo":
                    mes = q.get("mes", [""])[0]
                    with lock:
                        return self._enviar(200, servico.resumo(mes))
                if url.path == "/api/despesas":
                    mes = q.get("mes", [""])[0]
                    with lock:
                        return self._enviar(200, servico.despesas_do_mes(mes))
                if url.path == "/api/exportar":
                    mes = q.get("mes", [""])[0]
                    with lock:
                        corpo = servico.exportar_csv(mes).encode("utf-8-sig")
                    return self._enviar(200, corpo, "text/csv; charset=utf-8")
                if url.path == "/api/historico":
                    meses = int(q.get("meses", ["6"])[0])
                    ate = q.get("ate", [None])[0]
                    with lock:
                        return self._enviar(200, servico.historico(meses, ate))
            except ValidationError as e:
                return self._erro(400, str(e))
            except ValueError:
                return self._erro(400, "parâmetro inválido")
            return self._arquivo(url.path)

        def _id_da_rota(self, prefixo):
            resto = urlparse(self.path).path[len(prefixo):]
            if not resto.isdigit():
                raise ValidationError("id inválido")
            return int(resto)

        def do_PUT(self):
            try:
                if self.path.startswith("/api/despesas/"):
                    corpo = self._corpo()
                    did = self._id_da_rota("/api/despesas/")
                    with lock:
                        return self._enviar(200, servico.atualizar_despesa(
                            did, int(corpo.get("categoria_id", 0)), corpo.get("descricao"),
                            float(corpo.get("valor") or 0), corpo.get("data")))
                self._erro(404, "rota não encontrada")
            except ValidationError as e:
                self._erro(400, str(e))
            except LookupError as e:
                self._erro(404, str(e))
            except (TypeError, ValueError):
                self._erro(400, "dados inválidos")

        def do_DELETE(self):
            try:
                url = urlparse(self.path)
                if url.path.startswith("/api/despesas/"):
                    did = self._id_da_rota("/api/despesas/")
                    with lock:
                        servico.remover_despesa(did)
                    return self._enviar(204, b"", "application/json")
                if url.path.startswith("/api/categorias/"):
                    cid = self._id_da_rota("/api/categorias/")
                    forcar = parse_qs(url.query).get("forcar", ["0"])[0] == "1"
                    with lock:
                        servico.remover_categoria(cid, forcar)
                    return self._enviar(204, b"", "application/json")
                self._erro(404, "rota não encontrada")
            except ValidationError as e:
                self._erro(400, str(e))
            except LookupError as e:
                self._erro(404, str(e))
            except Conflito as e:
                self._erro(409, str(e))

        def do_POST(self):
            try:
                corpo = self._corpo()
                with lock:
                    if self.path == "/api/categorias":
                        return self._enviar(201, servico.criar_categoria(corpo.get("nome"), float(corpo.get("meta") or 0)))
                    if self.path == "/api/despesas":
                        return self._enviar(201, servico.registrar_despesa(
                            int(corpo.get("categoria_id", 0)), corpo.get("descricao"),
                            float(corpo.get("valor") or 0), corpo.get("data")))
                self._erro(404, "rota não encontrada")
            except ValidationError as e:
                self._erro(400, str(e))
            except LookupError as e:
                self._erro(404, str(e))
            except (TypeError, ValueError):
                self._erro(400, "dados inválidos")

        def _arquivo(self, caminho):
            alvo = (PUBLIC / ("index.html" if caminho in ("", "/") else caminho.lstrip("/"))).resolve()
            if PUBLIC.resolve() not in alvo.parents or not alvo.is_file():
                return self._erro(404, "não encontrado")
            tipo = mimetypes.guess_type(alvo.name)[0] or "application/octet-stream"
            self._enviar(200, alvo.read_bytes(), tipo)

    return Handler


def criar_servidor(servico, porta=8000, host="127.0.0.1"):
    import threading
    return ThreadingHTTPServer((host, porta), criar_handler(servico, threading.Lock()))
