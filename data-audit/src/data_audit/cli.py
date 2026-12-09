from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Sequence
from pathlib import Path
from typing import Any, cast

from .auditor import audit
from .errors import AuditError, ExitCode
from .models import DEFAULT_ABBREVIATIONS, CaseMode, NormalizeConfig
from .readers import read_table
from .reporter import build_report, write_export, write_report
from .schema import load_schema

CASE_MODES = frozenset({'title', 'upper', 'lower', 'keep'})


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog='data-audit', description='Audita e normaliza dados CSV, JSON e SQLite.')
    parser.add_argument('input', type=Path, help='arquivo CSV, JSON ou SQLite')
    source = parser.add_mutually_exclusive_group()
    source.add_argument('--table', help='tabela SQLite a ler')
    source.add_argument('--query', help='consulta SQL somente leitura para SQLite')
    parser.add_argument('--schema', type=Path, help='arquivo JSON com o esquema')
    parser.add_argument('--config', type=Path, help='arquivo JSON com regras de normalização')
    parser.add_argument('--out-dir', type=Path, default=Path('reports'), help='diretório dos relatórios')
    parser.add_argument('--export', type=Path, help='exporta cópia normalizada (.csv ou .json)')
    parser.add_argument('--fail-on-violations', action='store_true', help='retorna 1 se houver violações')
    return parser


def load_config(path: Path | None) -> NormalizeConfig:
    abbreviations = dict(DEFAULT_ABBREVIATIONS)
    if path is None:
        return NormalizeConfig(address_abbreviations=abbreviations)
    if not path.is_file():
        raise AuditError(ExitCode.INPUT, f'configuração inexistente: {path}')
    try:
        data: Any = json.loads(path.read_text(encoding='utf-8'))
    except ValueError as exc:
        raise AuditError(ExitCode.USAGE, f'configuração inválida em {path}: {exc}') from exc
    if not isinstance(data, dict):
        raise AuditError(ExitCode.USAGE, f'configuração deve ser um objeto JSON: {path}')
    case = data.get('case', 'title')
    collapse = data.get('collapse_spaces', True)
    strip = data.get('strip', True)
    extra = data.get('address_abbreviations', {})
    if case not in CASE_MODES or not isinstance(collapse, bool) or not isinstance(strip, bool) or not isinstance(extra, dict):
        raise AuditError(ExitCode.USAGE, f'valores inválidos na configuração: {path}')
    abbreviations.update({str(k).lower(): str(v) for k, v in extra.items()})
    return NormalizeConfig(
        case=cast(CaseMode, case),
        collapse_spaces=collapse,
        strip=strip,
        address_abbreviations=abbreviations,
    )


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    try:
        args = parser.parse_args(argv)
    except SystemExit as exc:
        return exc.code if isinstance(exc.code, int) else int(ExitCode.OK)
    try:
        if args.export is not None and args.export.resolve() == args.input.resolve():
            raise AuditError(ExitCode.USAGE, 'a exportação não pode sobrescrever o arquivo de entrada')
        table = read_table(args.input, sqlite_table=args.table, sqlite_query=args.query)
        result = audit(table, load_schema(args.schema), load_config(args.config))
        report = build_report(result)
        args.out_dir.mkdir(parents=True, exist_ok=True)
        stem = args.input.stem
        write_report(report, args.out_dir / f'{stem}.report.json', args.out_dir / f'{stem}.report.md')
        if args.export is not None:
            write_export(result, args.export)
    except AuditError as exc:
        print(f'data-audit: erro: {exc.message}', file=sys.stderr)
        return int(exc.code)
    except OSError as exc:
        print(f'data-audit: erro de leitura ou escrita: {exc}', file=sys.stderr)
        return int(ExitCode.INPUT)
    total = len(result.violations)
    print(f'data-audit: {total} violação(ões) em {len(table.rows)} registro(s)')
    if args.fail_on_violations and total > 0:
        return int(ExitCode.VIOLATIONS)
    return int(ExitCode.OK)
