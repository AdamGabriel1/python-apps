from __future__ import annotations

import json
import math
import re
from datetime import datetime
from pathlib import Path
from typing import cast

from .errors import AuditError, ExitCode
from .models import Cell, ColumnKind, ColumnSpec, ColumnType, Schema, Table, Violation

VALID_TYPES: frozenset[str] = frozenset({'string', 'integer', 'decimal', 'boolean', 'date'})
VALID_KINDS: frozenset[str] = frozenset({'name', 'address', 'code', 'plain'})
BOOLEAN_VALUES: frozenset[str] = frozenset({'true', 'false', '1', '0', 'sim', 'nao', 'não', 'yes', 'no'})
DATE_FORMATS: tuple[str, ...] = ('%Y-%m-%d', '%d/%m/%Y')
INTEGER_RE = re.compile(r'[+-]?[0-9]+')


def default_schema() -> Schema:
    return Schema(columns=())


def load_schema(path: Path | None) -> Schema:
    if path is None:
        return default_schema()
    try:
        data = json.loads(path.read_text(encoding='utf-8'))
    except (OSError, ValueError) as exc:
        raise AuditError(ExitCode.SCHEMA, 'esquema ilegível ou JSON malformado: ' + str(path) + ' (' + str(exc) + ')') from exc
    if not isinstance(data, dict) or not isinstance(data.get('columns'), list):
        raise AuditError(ExitCode.SCHEMA, 'esquema inválido, esperado objeto com lista columns: ' + str(path))
    specs = tuple(_parse_column(item, path) for item in data['columns'])
    names = [spec.name for spec in specs]
    duplicated = ', '.join(sorted({name for name in names if names.count(name) > 1}))
    if duplicated:
        raise AuditError(ExitCode.SCHEMA, 'colunas duplicadas no esquema ' + str(path) + ': ' + duplicated)
    return Schema(columns=specs)


def _parse_column(item: object, path: Path) -> ColumnSpec:
    if not isinstance(item, dict):
        raise AuditError(ExitCode.SCHEMA, 'coluna do esquema deve ser um objeto: ' + str(path))
    name = item.get('name')
    if not isinstance(name, str) or name == '':
        raise AuditError(ExitCode.SCHEMA, 'coluna sem nome válido no esquema: ' + str(path))
    ctype = item.get('type')
    if not isinstance(ctype, str) or ctype not in VALID_TYPES:
        raise AuditError(ExitCode.SCHEMA, 'tipo inválido na coluna ' + repr(name) + ': ' + repr(ctype))
    kind = item.get('kind', 'plain')
    if not isinstance(kind, str) or kind not in VALID_KINDS:
        raise AuditError(ExitCode.SCHEMA, 'regra de tipo inválida na coluna ' + repr(name) + ': ' + repr(kind))
    pattern = item.get('pattern')
    if pattern is not None:
        if not isinstance(pattern, str):
            raise AuditError(ExitCode.SCHEMA, 'pattern deve ser string na coluna ' + repr(name))
        try:
            re.compile(pattern)
        except re.error as exc:
            raise AuditError(ExitCode.SCHEMA, 'regex inválida na coluna ' + repr(name) + ': ' + str(exc)) from exc
    width = item.get('code_width')
    if width is not None and (isinstance(width, bool) or not isinstance(width, int) or width <= 0):
        raise AuditError(ExitCode.SCHEMA, 'code_width inválido na coluna ' + repr(name) + ': ' + repr(width))
    return ColumnSpec(
        name=name,
        type=cast(ColumnType, ctype),
        required=_flag(item, 'required', True, name, path),
        nullable=_flag(item, 'nullable', False, name, path),
        pattern=pattern,
        kind=cast(ColumnKind, kind),
        code_width=width,
    )


def _flag(item: dict[str, object], key: str, default: bool, name: str, path: Path) -> bool:
    value = item.get(key, default)
    if not isinstance(value, bool):
        raise AuditError(ExitCode.SCHEMA, key + ' deve ser booleano na coluna ' + repr(name) + ': ' + str(path))
    return value


def validate(table: Table, schema: Schema) -> tuple[Violation, ...]:
    present = set(table.columns)
    missing = ', '.join(spec.name for spec in schema.columns if spec.required and spec.name not in present)
    if missing:
        raise AuditError(ExitCode.SCHEMA, 'coluna obrigatória ausente em ' + table.source + ': ' + missing)
    checked = [spec for spec in schema.columns if spec.name in present]
    found: list[Violation] = []
    for index, row in enumerate(table.rows, start=1):
        for spec in checked:
            found.extend(_check_cell(index, spec, row.get(spec.name)))
    return tuple(found)


def _check_cell(index: int, spec: ColumnSpec, value: Cell) -> list[Violation]:
    if value is None or (isinstance(value, str) and value.strip() == ''):
        if spec.nullable:
            return []
        return [Violation(row=index, column=spec.name, rule='not_null', message='valor ausente', value=None)]
    text = str(value).strip()
    found: list[Violation] = []
    if not _matches_type(text, spec.type):
        found.append(Violation(row=index, column=spec.name, rule='type_' + spec.type, message='esperado ' + spec.type, value=value))
    if spec.pattern is not None and re.fullmatch(spec.pattern, text) is None:
        found.append(Violation(row=index, column=spec.name, rule='pattern', message='valor fora do padrão', value=value))
    return found


def _matches_type(text: str, ctype: str) -> bool:
    if ctype == 'string':
        return True
    if ctype == 'integer':
        return INTEGER_RE.fullmatch(text) is not None
    if ctype == 'decimal':
        try:
            return math.isfinite(float(text))
        except ValueError:
            return False
    if ctype == 'boolean':
        return text.lower() in BOOLEAN_VALUES
    return _is_date(text)


def _is_date(text: str) -> bool:
    for fmt in DATE_FORMATS:
        try:
            datetime.strptime(text, fmt)
        except ValueError:
            continue
        return True
    return False
