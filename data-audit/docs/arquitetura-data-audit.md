# data-audit: arquitetura

Fonte: SPEC.md e docs/requisitos-data-audit.md. As decisões estão em docs/adr/. Este documento é design, sem código implementado nem validado.

## 1. Módulos (src/data_audit/)

Os 5 módulos do SPEC são mantidos. Foram adicionados 3 módulos pequenos (models, errors, auditor) para evitar dependências circulares e manter o núcleo testável sem I/O (ver ADR-0001).

| Módulo | Responsabilidade | Pode importar |
|---|---|---|
| errors.py | `AuditError` e códigos de saída | nada |
| models.py | dataclasses imutáveis (Table, Violation, Schema, etc.) | errors |
| readers.py | I/O de entrada: CSV, JSON, SQLite -> `Table` | models, errors |
| schema.py | carregar esquema (JSON ou padrão) e validar `Table` -> violações | models, errors |
| normalizers.py | funções puras de detecção e normalização por campo | models |
| auditor.py | caso de uso: orquestra schema + normalizers sobre uma `Table` e devolve `AuditResult` (sem I/O) | models, schema, normalizers |
| reporter.py | `AuditResult` -> JSON, Markdown e exportação normalizada | models, errors |
| cli.py | argparse, composição, mapeamento de erros para exit code | todos |

Regra: models, errors, normalizers e auditor não fazem I/O. Só readers, reporter (escrita) e cli tocam o sistema de arquivos ou o banco. Dependências são apenas de cima para baixo na tabela; nenhum módulo importa cli.

## 2. Fluxo

```
cli -> readers.read_table(source) -> Table
    -> schema.load_schema(path|None) -> Schema
    -> auditor.audit(table, schema, config) -> AuditResult
    -> reporter.write_json / write_markdown / write_export
```

## 3. Contratos (tipos)

```python
# errors.py
class ExitCode(IntEnum): OK=0; VIOLATIONS=1; USAGE=2; INPUT=3; SCHEMA=4
class AuditError(Exception):
    code: ExitCode; message: str   # mensagem cita arquivo/tabela/coluna

# models.py
Cell = str | int | float | bool | None
Row = dict[str, Cell]
@dataclass(frozen=True) class Table:
    columns: tuple[str, ...]; rows: tuple[Row, ...]
    source: str; encoding: str | None; row_issues: tuple[Violation, ...]
@dataclass(frozen=True) class Violation:
    row: int            # 1-based, índice do registro de dados (sem cabeçalho)
    column: str | None; rule: str; message: str; value: Cell = None
@dataclass(frozen=True) class ColumnSpec:
    name: str; type: Literal['string','integer','decimal','boolean','date']
    required: bool = True; nullable: bool = False
    pattern: str | None = None      # regex (re.fullmatch)
    kind: Literal['name','address','code','plain'] = 'plain'
    code_width: int | None = None   # só kind='code'
@dataclass(frozen=True) class Schema: columns: tuple[ColumnSpec, ...]
@dataclass(frozen=True) class NormalizeConfig:
    case: Literal['title','upper','lower','keep'] = 'title'
    collapse_spaces: bool = True; strip: bool = True
    address_abbreviations: Mapping[str, str]
@dataclass(frozen=True) class AuditResult:
    table: Table; violations: tuple[Violation, ...]
    normalized_rows: tuple[Row, ...]; encoding: str | None

# readers.py
def read_table(path: Path, *, sqlite_table: str | None = None, sqlite_query: str | None = None) -> Table

# schema.py
def default_schema() -> Schema
def load_schema(path: Path | None) -> Schema
def validate(table: Table, schema: Schema) -> tuple[Violation, ...]   # AuditError(SCHEMA) se coluna obrigatória ausente

# normalizers.py (todas puras e idempotentes)
def normalize_name(v: str, cfg: NormalizeConfig) -> str
def detect_name_issues(v: str) -> tuple[str, ...]        # regras: double_space, inconsistent_case, invalid_char, unexpected_digit
def normalize_address(v: str, cfg: NormalizeConfig) -> str
def detect_address_issues(v: str, cfg) -> tuple[str, ...]
def normalize_code(v: str, width: int | None) -> str
def detect_code_issues(v: str, width: int | None, pattern: str | None) -> tuple[str, ...]  # lost_leading_zeros, bad_char, bad_format

# auditor.py
def audit(table: Table, schema: Schema, cfg: NormalizeConfig) -> AuditResult

# reporter.py
def build_report(result: AuditResult) -> dict[str, object]   # chaves: source, encoding, total_records, total_violations, by_rule, by_column, examples
def render_markdown(report: dict[str, object]) -> str
def write_report(report, json_path: Path, md_path: Path) -> None
def write_export(result: AuditResult, path: Path) -> None     # formato pela extensão .csv/.json
```

## 4. Decisões sobre as pendências do PM (propostas, a confirmar)

| # | Pendência | Decisão | ADR |
|---|---|---|---|
| 1 | Config de normalização | arquivo JSON opcional `--config` (campos de NormalizeConfig); padrão embutido | 0003 |
| 2 | Abreviações de endereço | tabela padrão pequena embutida (ex.: av, avenida -> Av.; r, rua -> R.), sobrescrevível pela config | 0003 |
| 3 | Padrão de códigos | definido por coluna no esquema (`pattern`, `code_width`); sem padrão global | 0003 |
| 4 | Formato do esquema | JSON `{"columns":[{...ColumnSpec...}]}` | 0003 |
| 5 | Flag SQLite | `--table NOME` ou `--query SQL`, mutuamente exclusivas; banco aberto somente leitura | 0004 |
| 6 | Cabeçalho duplicado ou sem nome | erro estrutural (INPUT) | 0002 |
| 7 | Formato da exportação | `--export CAMINHO`; formato pela extensão (.csv ou .json) | 0005 |
| 8 | pyproject.toml | criar (setuptools, layout src, script `data-audit = data_audit.cli:main`) | 0001 |

## 5. Códigos de saída
0 auditoria concluída; 1 violações encontradas (somente com `--fail-on-violations`); 2 uso inválido (argparse); 3 erro de entrada (inexistente, vazio, malformado, tabela ou coluna inexistente, cabeçalho inválido); 4 erro estrutural de esquema (coluna obrigatória ausente, esquema inválido).

## 6. Estratégia de testes (guia para o desenvolvedor)
- Unidade pura em normalizers e auditor (parametrizados; incluir idempotência: `f(f(x)) == f(x)`).
- readers com `tmp_path`; SQLite com banco criado em `tmp_path`; nenhum acesso à rede.
- cli via `main(argv) -> int` chamado direto, sem subprocesso.
- reporter: JSON com ordem de chaves e listas ordenadas para ser determinístico.
- Hash do arquivo de entrada antes e depois (CA4.2).

## 7. Riscos
- Leitura integral em memória: aceitável para a escala local alvo; arquivos muito grandes não são tratados (não otimizado).
- Fallback Latin-1 nunca falha, então pode mascarar arquivos de outro encoding; mitigado registrando o encoding no relatório.
- Regras de nome (caracteres inválidos) são heurísticas e podem ter falsos positivos com nomes não latinos; precisam de revisão do PM.
- Nada foi executado ou validado até aqui.
