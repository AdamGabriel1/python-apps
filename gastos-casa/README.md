# gastos-casa

Controle de gastos da casa: categorias com meta mensal, lançamento de despesas, resumo do mês mostrando o que estourou, exportação em CSV e histórico dos últimos meses.

Sem dependências externas:

- **Backend:** Python com `http.server` e `sqlite3` (biblioteca padrão). Camadas: `app/db.py` (banco), `app/servico.py` (regras), `app/web.py` (HTTP).
- **Interface:** `public/index.html`, em JavaScript puro.

## Como rodar

```sh
python3 main.py                              # http://127.0.0.1:8000, banco gastos.db
python3 main.py --porta 8080 --banco ~/gastos.db
python3 -m unittest -v                       # testes
```

## Funcionalidades

- **Categorias** com meta mensal. Apagar uma categoria que tem despesas exige confirmação, porque as despesas vão junto.
- **Despesas**: lançar, editar, apagar. Valor maior que zero, data real no formato `AAAA-MM-DD`.
- **Resumo do mês**: total por categoria, meta, saldo e alerta quando a meta estoura.
- **Exportação CSV** do mês, com `;` como separador e vírgula decimal, pronta para abrir no Excel em português.
- **Histórico**: total por mês nos últimos N meses.

## API

| Método | Rota | Descrição |
|---|---|---|
| GET | `/api/categorias` | Lista categorias e metas |
| POST | `/api/categorias` | `{"nome": "...", "meta": 500}` |
| DELETE | `/api/categorias/{id}?forcar=1` | Remove. 409 se houver despesas e `forcar=1` não for enviado |
| GET | `/api/despesas?mes=AAAA-MM` | Despesas do mês |
| POST | `/api/despesas` | `{"categoria_id", "descricao", "valor", "data"}` |
| PUT | `/api/despesas/{id}` | Substitui os campos de uma despesa |
| DELETE | `/api/despesas/{id}` | Remove (204) |
| GET | `/api/resumo?mes=AAAA-MM` | Total por categoria, meta, saldo e alerta |
| GET | `/api/exportar?mes=AAAA-MM` | CSV do mês |
| GET | `/api/historico?meses=6&ate=AAAA-MM` | Total por mês, do mais antigo ao mais recente |

## Segurança

Só escuta em `127.0.0.1`. **Não há login**: não exponha na rede sem colocar autenticação na frente (por exemplo, um proxy com senha).

## Licença

MIT. Veja [LICENSE](LICENSE).
