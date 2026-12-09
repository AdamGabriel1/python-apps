# data-audit

Ferramenta CLI para auditar e normalizar dados tabulares locais: CSV, JSON (lista de objetos) e SQLite.
Usa apenas a biblioteca padrão do Python. Requisito: Python 3.10+.

## Instalação

```bash
python3 -m venv .venv && . .venv/bin/activate
pip install -e .
data-audit --help
```

Com Docker (monte o diretório de dados em `/data`):

```bash
docker build -t data-audit .
docker run --rm -v "$PWD:/data" data-audit dados.csv --out-dir /data/reports
```

## Uso

```bash
data-audit clientes.csv                       # auditoria básica
data-audit clientes.csv --schema esquema.json # valida tipos e regras
data-audit base.db --table clientes           # tabela SQLite
data-audit base.db --query "SELECT * FROM clientes WHERE ativo = 1"
data-audit clientes.csv --export limpo.csv    # cópia normalizada (nunca sobrescreve a entrada)
data-audit clientes.csv --fail-on-violations  # código de saída 1 se houver violações
```

Opções principais: `--schema`, `--config`, `--table` / `--query` (mutuamente exclusivos),
`--out-dir` (padrão `reports`), `--export` (`.csv` ou `.json`), `--fail-on-violations`.

## Esquema

Arquivo JSON com a lista `columns`. Cada coluna aceita:

| Campo | Padrão | Significado |
|---|---|---|
| `name` | obrigatório | nome da coluna |
| `type` | obrigatório | `string`, `integer`, `decimal`, `boolean`, `date` |
| `required` | `true` | a coluna precisa existir no arquivo |
| `nullable` | `false` | aceita valor vazio ou ausente |
| `pattern` | — | expressão regular que o valor deve cumprir (fullmatch) |
| `kind` | `plain` | `name`, `address`, `code` ou `plain` (regras de normalização) |
| `code_width` | — | largura esperada de códigos, para detectar zeros à esquerda perdidos |

Exemplo:

```json
{"columns": [
  {"name": "id", "type": "integer", "nullable": false},
  {"name": "nome", "type": "string", "kind": "name"},
  {"name": "codigo", "type": "string", "kind": "code", "code_width": 5}
]}
```

Violações de esquema viram registros no relatório e não interrompem a auditoria. Erros estruturais
(arquivo ilegível, JSON malformado, coluna obrigatória ausente) interrompem com código de saída diferente de zero.

## Códigos de saída

| Código | Significado |
|---|---|
| 0 | sucesso (com ou sem violações, salvo `--fail-on-violations`) |
| 1 | violações encontradas com `--fail-on-violations` |
| 2 | uso inválido ou configuração/export inválido |
| 3 | entrada ilegível, vazia ou inexistente |
| 4 | esquema inválido |

## Saídas

Em `--out-dir` (padrão `reports/`), para `<nome>` = nome do arquivo sem extensão:

- `<nome>.report.json`: métricas gerais, contagem por regra e campo, exemplos de registros problemáticos.
- `<nome>.report.md`: resumo legível do mesmo conteúdo.

## Desenvolvimento

```bash
python -m pytest -q                 # suíte de testes
python scripts/gate.py              # compila e roda os testes (usado como quality gate)
```
