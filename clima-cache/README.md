# clima-cache

Clima atual por cidade, em três formas: linha de comando, API HTTP e biblioteca. Usa a API pública [Open-Meteo](https://open-meteo.com), que não exige chave, e guarda as respostas em cache para não repetir chamadas. Só usa a biblioteca padrão do Python (3.11+).

## Linha de comando

```sh
python3 clima.py "Maués"
```

```
Maués, Amazonas, Brasil
  31.2 °C · parcialmente nublado · vento 9.5 km/h
  medido em 2026-11-28T12:00
```

## API HTTP

```sh
python3 servidor.py --porta 8000 --ttl 600
curl "http://127.0.0.1:8000/api/clima?cidade=Maués"
curl http://127.0.0.1:8000/healthz
```

```json
{"cidade": "Maués", "uf": "Amazonas", "pais": "Brasil",
 "temperatura_c": 31.2, "vento_kmh": 9.5, "hora": "2026-11-28T12:00",
 "condicao": "parcialmente nublado", "cache": false}
```

| Opção | Padrão | Descrição |
|---|---|---|
| `--host` | `127.0.0.1` | Endereço de escuta. Use `0.0.0.0` só atrás de um proxy |
| `--porta` | `8000` | Porta |
| `--ttl` | `600` | Validade do cache, em segundos |

| Status | Quando |
|---|---|
| 200 | Clima encontrado |
| 400 | Cidade vazia |
| 404 | Cidade não encontrada ou rota inexistente |
| 502 | Falha ao consultar o serviço de clima |

`Ctrl+C` e `SIGTERM` encerram o servidor com segurança.

## Como funciona

- **Cache TTL com limite** (`cache.py`): entradas expiram depois do TTL e, acima do limite de itens, sai a menos usada recentemente. Tem trava para uso com threads.
- **Serviço** (`clima.py`): converte o nome da cidade em coordenadas e busca a previsão atual. A condição do tempo vem do código WMO, traduzido para português.
- **Servidor** (`servidor.py`): `ThreadingHTTPServer` da biblioteca padrão.

## Testes

```sh
python3 -m unittest -v
```

Os testes usam um buscador falso e um servidor local temporário, então não precisam de internet.

## Licença

MIT. Veja [LICENSE](LICENSE).
