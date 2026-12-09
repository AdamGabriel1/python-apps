import json
import threading
import unittest
import urllib.error
import urllib.parse
import urllib.request

from cache import TTLCache
from clima import ServicoClima
from servidor import criar_servidor


def buscador_falso(url):
    if "geocoding" in url:
        return {"results": [{"name": "Maués", "admin1": "Amazonas", "country": "Brasil",
                             "latitude": -3.38, "longitude": -57.72}]}
    return {"current_weather": {"temperature": 31.2, "windspeed": 9.5, "weathercode": 2,
                               "time": "2026-11-28T12:00"}}


class ServidorHTTP(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        servico = ServicoClima(TTLCache(600), buscar=buscador_falso)
        cls.servidor = criar_servidor("127.0.0.1", 0, 600, servico=servico)
        cls.base = f"http://127.0.0.1:{cls.servidor.server_address[1]}"
        threading.Thread(target=cls.servidor.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.servidor.shutdown()
        cls.servidor.server_close()

    def get(self, caminho):
        try:
            with urllib.request.urlopen(self.base + caminho, timeout=5) as r:
                return r.status, json.loads(r.read())
        except urllib.error.HTTPError as e:
            with e:
                return e.code, json.loads(e.read())

    def test_clima_com_descricao(self):
        status, corpo = self.get("/api/clima?" + urllib.parse.urlencode({"cidade": "Maués"}))
        self.assertEqual(status, 200)
        self.assertEqual(corpo["condicao"], "parcialmente nublado")
        self.assertEqual(corpo["temperatura_c"], 31.2)

    def test_cidade_vazia_400(self):
        status, corpo = self.get("/api/clima?cidade=")
        self.assertEqual(status, 400)
        self.assertIn("cidade", corpo["erro"])

    def test_rota_inexistente_404(self):
        status, _ = self.get("/nada")
        self.assertEqual(status, 404)

    def test_healthz(self):
        status, corpo = self.get("/healthz")
        self.assertEqual((status, corpo), (200, {"status": "ok"}))


if __name__ == "__main__":
    unittest.main()
