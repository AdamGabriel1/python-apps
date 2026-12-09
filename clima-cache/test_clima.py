import unittest

from cache import TTLCache
from clima import ServicoClima, descrever_condicao


class FalsoBuscador:
    def __init__(self):
        self.chamadas = 0

    def __call__(self, url):
        self.chamadas += 1
        if "geocoding" in url:
            return {"results": [{"name": "Maués", "admin1": "Amazonas", "country": "Brasil",
                                 "latitude": -3.38, "longitude": -57.72}]}
        return {"current_weather": {"temperature": 31.2, "windspeed": 9.5, "time": "2026-11-28T12:00"}}


class Relogio:
    def __init__(self):
        self.t = 0.0

    def __call__(self):
        return self.t


class ClimaTest(unittest.TestCase):
    def test_primeira_consulta_busca_e_segunda_usa_cache(self):
        busca = FalsoBuscador()
        servico = ServicoClima(TTLCache(600), buscar=busca)
        primeira = servico.clima_atual("Maués")
        segunda = servico.clima_atual("maués")
        self.assertFalse(primeira["cache"])
        self.assertTrue(segunda["cache"])
        self.assertEqual(busca.chamadas, 2)  # geocoding + previsão, só uma vez
        self.assertEqual(primeira["cidade"], "Maués")
        self.assertEqual(primeira["temperatura_c"], 31.2)

    def test_cache_expira(self):
        relogio = Relogio()
        busca = FalsoBuscador()
        servico = ServicoClima(TTLCache(60, relogio=relogio), buscar=busca)
        servico.clima_atual("Maués")
        relogio.t = 61
        self.assertFalse(servico.clima_atual("Maués")["cache"])
        self.assertEqual(busca.chamadas, 4)

    def test_cidade_vazia(self):
        servico = ServicoClima(TTLCache(60), buscar=FalsoBuscador())
        with self.assertRaises(ValueError):
            servico.clima_atual("   ")

    def test_descricao_do_codigo_wmo(self):
        self.assertEqual(descrever_condicao(0), "céu limpo")
        self.assertEqual(descrever_condicao(95), "trovoada")
        self.assertEqual(descrever_condicao(12345), "indisponível")
        self.assertEqual(descrever_condicao(None), "indisponível")

    def test_cidade_inexistente(self):
        servico = ServicoClima(TTLCache(60), buscar=lambda url: {"results": []})
        with self.assertRaises(LookupError):
            servico.clima_atual("Xyzzy")


if __name__ == "__main__":
    unittest.main()
