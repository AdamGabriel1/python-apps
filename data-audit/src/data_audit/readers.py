from __future__ import annotations

import csv
import io
import json
import sqlite3
from pathlib import Path

from .errors import AuditError, ExitCode
from .models import Cell, Row, Table, Violation

SQLITE_SUFFIXES = frozenset({'.db', '.sqlite', '.sqlite3'})


def read_table(path: Path, *, sqlite_table: str | None = None, sqlite_query: str | None = None) -> Table:
    if sqlite_table and sqlite_query:
        raise AuditError(ExitCode.USAGE, 'use --table ou --query, não ambos')
    if not path.is_file():
        raise AuditError(ExitCode.INPUT, f'arquivo inexistente: {path}')
    if path.stat().st_size == 0:
        raise AuditError(ExitCode.INPUT, f'arquivo vazio: {path}')
    suffix = path.suffix.lower()
    if suffix in SQLITE_SUFFIXES:
        return _read_sqlite(path, sqlite_table, sqlite_query)
    if sqlite_table or sqlite_query:
        raise AuditError(ExitCode.USAGE, '--table e --query só se aplicam a bancos SQLite')
    text, encoding = _decode(path.read_bytes())
    if not text.strip():
        raise AuditError(ExitCode.INPUT, f'arquivo vazio: {path}')
    if suffix == '.csv':
        return _read_csv(text, str(path), encoding)
    if suffix == '.json':
        return _read_json(text, str(path), encoding)
    raise AuditError(ExitCode.INPUT, f'formato não suportado: {path.name}')


def _decode(raw: bytes) -> tuple[str, str]:
    try:
        return raw.decode('utf-8-sig'), 'utf-8'
    except UnicodeDecodeError:
        return raw.decode('latin-1'), 'latin-1'


def _read_csv(text: str, source: str, encoding: str) -> Table:
    reader = csv.reader(io.StringIO(text))
    header = [name.strip() for name in next(reader, [])]
    if not header or any(name == '' for name in header):
        raise AuditError(ExitCode.INPUT, f'cabeçalho vazio ou com coluna sem nome: {source}')
    if len(set(header)) != len(header):
        raise AuditError(ExitCode.INPUT, f'cabeçalho com colunas duplicadas: {source}')
    columns = tuple(header)
    rows: list[Row] = []
    issues: list[Violation] = []
    for values in reader:
        if not values:
            continue
        index = len(rows) + 1
        if len(values) != len(columns):
            issues.append(Violation(row=index, column=None, rule='column_count', message=f'esperado {len(columns)} colunas, encontrado {len(values)}'))
        rows.append({c: (values[i] if i < len(values) else None) for i, c in enumerate(columns)})
    return Table(columns, tuple(rows), source, encoding, tuple(issues))


def _read_json(text: str, source: str, encoding: str) -> Table:
    try:
        data = json.loads(text)
    except json.JSONDecodeError as exc:
        raise AuditError(ExitCode.INPUT, f'JSON malformado em {source}: linha {exc.lineno}, coluna {exc.colno} ({exc.msg})') from exc
    if not isinstance(data, list) or not all(isinstance(item, dict) for item in data):
        raise AuditError(ExitCode.INPUT, f'JSON deve ser uma lista de objetos: {source}')
    columns: list[str] = []
    seen: set[str] = set()
    for item in data:
        for key in item:
            if key not in seen:
                seen.add(key)
                columns.append(key)
    rows: list[Row] = []
    issues: list[Violation] = []
    for index, item in enumerate(data, start=1):
        row: Row = {}
        for column in columns:
            value = item.get(column)
            if isinstance(value, (dict, list)):
                value = json.dumps(value, ensure_ascii=False)
            row[column] = value
        rows.append(row)
        missing = [c for c in columns if c not in item]
        if missing:
            issues.append(Violation(row=index, column=None, rule='column_count', message='colunas ausentes no objeto: ' + ', '.join(missing)))
    return Table(tuple(columns), tuple(rows), source, encoding, tuple(issues))


def _read_sqlite(path: Path, table: str | None, query: str | None) -> Table:
    if not table and not query:
        raise AuditError(ExitCode.USAGE, 'para SQLite informe --table NOME ou --query SQL')
    uri = f'{path.resolve().as_uri()}?mode=ro'
    try:
        conn = sqlite3.connect(uri, uri=True)
    except sqlite3.Error as exc:
        raise AuditError(ExitCode.INPUT, f'não foi possível abrir {path}: {exc}') from exc
    try:
        if table:
            found = conn.execute("SELECT 1 FROM sqlite_master WHERE type IN ('table', 'view') AND name = ?", (table,)).fetchone()
            if found is None:
                raise AuditError(ExitCode.INPUT, f'tabela inexistente: {table} em {path}')
            sql = 'SELECT * FROM "' + table.replace('"', '""') + '"'
        else:
            sql = query or ''
        cursor = conn.execute(sql)
        names = tuple(d[0] for d in (cursor.description or ()))
        if not names or len(set(names)) != len(names):
            raise AuditError(ExitCode.INPUT, f'consulta sem colunas ou com colunas duplicadas em {path}')
        rows = tuple({n: _cell(v) for n, v in zip(names, r)} for r in cursor.fetchall())
    except sqlite3.Error as exc:
        raise AuditError(ExitCode.INPUT, f'erro ao ler SQLite {path}: {exc}') from exc
    finally:
        conn.close()
    return Table(names, rows, str(path), None, ())


def _cell(value: object) -> Cell:
    if isinstance(value, bytes):
        return value.decode('utf-8', errors='replace')
    if value is None or isinstance(value, (str, int, float, bool)):
        return value
    return str(value)
