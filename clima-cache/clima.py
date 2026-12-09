"""Consulta o clima atual pela API pública Open-Meteo (sem chave), com cache."""

import json
import urllib.parse
import urllib.request
from typing import Callable

from cache import TTLCache

GEOCODING = "https://geocoding-api.open-meteo.com/v1/search"
PREVISAO = "https://api.open-meteo.com/v1/forecast"

Buscador = Callable[[str], dict]

# Códigos de condição do tempo da OMS (WMO), usados pela Open-Meteo.
CONDICOES = {
    0: "céu limpo", 1: "predominantemente limpo", 2: "parcialmente nublado", 3: "nublado",
    45: "neblina", 48: "neblina com geada",
    51: "garoa fraca", 53: "garoa moderada", 55: "garoa forte",
    61: "chuva fraca", 63: "chuva moderada", 65: "chuva forte",
    80: "pancadas fracas", 81: "pancadas moderadas", 82: "pancadas fortes",
    95: "trovoada", 96: "trovoada com granizo fraco", 99: "trovoada com granizo forte",
}


def descrever_condicao(codigo) -> str:
    """Traduz o código WMO para texto. Códigos desconhecidos viram 'indisponível'."""
    try:
        return CONDICOES.get(int(codigo), "indisponível")
    except (TypeError, ValueError):
        return "indisponível"


def buscar_json(url: str) -> dict:
    with urllib.request.urlopen(url, timeout=10) as resp:
        return json.loads(resp.read().decode("utf-8"))


class ServicoClima:
    def __init__(self, cache: TTLCache, buscar: Buscador = buscar_json):
        self.cache = cache
        self.buscar = buscar

    def _localizar(self, cidade: str) -> dict:
        url = GEOCODING + "?" + urllib.parse.urlencode({"name": cidade, "count": 1, "language": "pt"})
        resultados = self.buscar(url).get("results") or []
        if not resultados:
            raise LookupError(f"cidade não encontrada: {cidade}")
        r = resultados[0]
        return {"nome": r["name"], "uf": r.get("admin1", ""), "pais": r.get("country", ""),
                "latitude": r["latitude"], "longitude": r["longitude"]}

    def clima_atual(self, cidade: str) -> dict:
        chave = cidade.strip().lower()
        if not chave:
            raise ValueError("informe o nome da cidade")
        cacheado = self.cache.obter(chave)
        if cacheado is not None:
            return {**cacheado, "cache": True}

        local = self._localizar(cidade)
        url = PREVISAO + "?" + urllib.parse.urlencode({
            "latitude": local["latitude"], "longitude": local["longitude"], "current_weather": "true",
        })
        atual = self.buscar(url).get("current_weather")
        if not atual:
            raise RuntimeError("serviço de clima não retornou dados")
        resultado = {
            "cidade": local["nome"], "uf": local["uf"], "pais": local["pais"],
            "temperatura_c": atual["temperature"], "vento_kmh": atual["windspeed"],
            "hora": atual["time"],
            "condicao": descrever_condicao(atual.get("weathercode")),
        }
        self.cache.guardar(chave, resultado)
        return {**resultado, "cache": False}


def main(argv=None) -> int:
    """Uso: python3 clima.py "Maués" — imprime o clima no terminal."""
    import sys

    args = sys.argv[1:] if argv is None else argv
    if not args or args[0] in ("-h", "--ajuda"):
        print('uso: python3 clima.py "nome da cidade"')
        return 0 if args else 2
    servico = ServicoClima(TTLCache(600))
    try:
        r = servico.clima_atual(" ".join(args))
    except (ValueError, LookupError, RuntimeError) as e:
        print(f"clima: {e}", file=sys.stderr)
        return 1
    except Exception as e:  # rede fora, timeout, resposta inesperada
        print(f"clima: falha ao consultar o serviço ({e.__class__.__name__})", file=sys.stderr)
        return 1
    local = ", ".join(p for p in (r["cidade"], r["uf"], r["pais"]) if p)
    print(f"{local}")
    print(f"  {r['temperatura_c']} °C · {r['condicao']} · vento {r['vento_kmh']} km/h")
    print(f"  medido em {r['hora']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
