from __future__ import annotations

import csv
import json
from pathlib import Path
from typing import Any

from .errors import AuditError, ExitCode
from .models import AuditResult, Violation

EXAMPLE_LIMIT = 5
TABLE_LEVEL = '(tabela)'


def build_report(result: AuditResult) -> dict[str, Any]:
    by_rule: dict[str, int] = {}
    by_column: dict[str, int] = {}
    for violation in result.violations:
        by_rule[violation.rule] = by_rule.get(violation.rule, 0) + 1
        column = violation.column if violation.column is not None else TABLE_LEVEL
        by_column[column] = by_column.get(column, 0) + 1
    ordered = sorted(result.violations, key=_sort_key)
    return {
        'source': result.table.source,
        'encoding': result.encoding,
        'total_records': len(result.table.rows),
        'total_violations': len(result.violations),
        'by_rule': dict(sorted(by_rule.items())),
        'by_column': dict(sorted(by_column.items())),
        'examples': [_violation_dict(v) for v in ordered[:EXAMPLE_LIMIT]],
    }


def render_markdown(report: dict[str, Any]) -> str:
    encoding = report['encoding'] or 'n/a'
    lines = [
        '# Relatório data-audit',
        '',
        '- Fonte: `' + str(report['source']) + '`',
        '- Encoding: ' + str(encoding),
        '- Registros: ' + str(report['total_records']),
        '- Violações: ' + str(report['total_violations']),
        '',
        '## Violações por regra',
        '',
        *_table(report['by_rule'], 'regra'),
        '',
        '## Violações por campo',
        '',
        *_table(report['by_column'], 'campo'),
        '',
        '## Exemplos',
        '',
    ]
    if not report['examples']:
        lines.append('Nenhum exemplo.')
    for example in report['examples']:
        column = example['column'] if example['column'] is not None else TABLE_LEVEL
        lines.append(
            '- linha ' + str(example['row']) + ', campo ' + str(column) + ': ' + str(example['rule'])
            + ' (valor: ' + repr(example['value']) + ')'
        )
    return '\n'.join(lines) + '\n'


def write_report(report: dict[str, Any], json_path: Path, md_path: Path) -> None:
    json_path.parent.mkdir(parents=True, exist_ok=True)
    md_path.parent.mkdir(parents=True, exist_ok=True)
    json_path.write_text(json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True) + '\n', encoding='utf-8')
    md_path.write_text(render_markdown(report), encoding='utf-8')


def write_export(result: AuditResult, path: Path) -> None:
    suffix = path.suffix.lower()
    if suffix not in ('.csv', '.json'):
        raise AuditError(ExitCode.USAGE, 'formato de exportação não suportado: ' + path.name + ' (use .csv ou .json)')
    columns = result.table.columns
    path.parent.mkdir(parents=True, exist_ok=True)
    if suffix == '.csv':
        with path.open('w', encoding='utf-8', newline='') as handle:
            writer = csv.writer(handle)
            writer.writerow(columns)
            for row in result.normalized_rows:
                writer.writerow(['' if row.get(column) is None else row.get(column) for column in columns])
        return
    data = [{column: row.get(column) for column in columns} for row in result.normalized_rows]
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def _table(counts: dict[str, int], label: str) -> list[str]:
    if not counts:
        return ['Nenhuma violação.']
    rows = ['| ' + label + ' | quantidade |', '| --- | --- |']
    rows.extend('| ' + key + ' | ' + str(count) + ' |' for key, count in counts.items())
    return rows


def _sort_key(violation: Violation) -> tuple[int, str, str]:
    return (violation.row, violation.column or '', violation.rule)


def _violation_dict(violation: Violation) -> dict[str, Any]:
    return {
        'row': violation.row,
        'column': violation.column,
        'rule': violation.rule,
        'message': violation.message,
        'value': violation.value,
    }
