from __future__ import annotations

from .models import AuditResult, ColumnSpec, NormalizeConfig, Row, Schema, Table, Violation
from .normalizers import (
    detect_address_issues,
    detect_code_issues,
    detect_name_issues,
    normalize_address,
    normalize_code,
    normalize_name,
)
from .schema import validate


def audit(table: Table, schema: Schema, cfg: NormalizeConfig) -> AuditResult:
    violations: list[Violation] = list(table.row_issues)
    violations.extend(validate(table, schema))
    checked = [spec for spec in schema.columns if spec.name in table.columns]
    normalized: list[Row] = []
    for index, row in enumerate(table.rows, start=1):
        new_row: Row = dict(row)
        for spec in checked:
            value = row.get(spec.name)
            if not isinstance(value, str):
                continue
            violations.extend(_detect(index, spec, value, cfg))
            new_row[spec.name] = _normalize(spec, value, cfg)
        normalized.append(new_row)
    return AuditResult(
        table=table,
        violations=tuple(violations),
        normalized_rows=tuple(normalized),
        encoding=table.encoding,
    )


def _detect(index: int, spec: ColumnSpec, value: str, cfg: NormalizeConfig) -> list[Violation]:
    if spec.kind == 'name':
        rules = detect_name_issues(value)
    elif spec.kind == 'address':
        rules = detect_address_issues(value, cfg)
    elif spec.kind == 'code':
        rules = detect_code_issues(value, spec.code_width, None)
    else:
        return []
    return [
        Violation(row=index, column=spec.name, rule=rule, message=spec.kind + ': ' + rule, value=value)
        for rule in rules
    ]


def _normalize(spec: ColumnSpec, value: str, cfg: NormalizeConfig) -> str:
    if spec.kind == 'name':
        return normalize_name(value, cfg)
    if spec.kind == 'address':
        return normalize_address(value, cfg)
    if spec.kind == 'code':
        return normalize_code(value, spec.code_width)
    return value
