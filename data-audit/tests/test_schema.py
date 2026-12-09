import json

import pytest

from data_audit.errors import AuditError, ExitCode
from data_audit.models import ColumnSpec, Schema, Table
from data_audit.schema import load_schema, validate


def _table(columns, rows):
    return Table(columns=tuple(columns), rows=tuple(rows), source='x.csv', encoding='utf-8')


def test_missing_required_column_is_structural_error():
    schema = Schema(columns=(ColumnSpec(name='id', type='integer'),))
    with pytest.raises(AuditError) as exc:
        validate(_table(['nome'], [{'nome': 'A'}]), schema)
    assert exc.value.code == ExitCode.SCHEMA


def test_invalid_integer_is_row_violation_and_audit_continues():
    schema = Schema(columns=(ColumnSpec(name='id', type='integer'),))
    table = _table(['id'], [{'id': '1'}, {'id': 'abc'}, {'id': '3'}])
    violations = validate(table, schema)
    assert len(violations) == 1
    assert violations[0].row == 2
    assert violations[0].column == 'id'
    assert violations[0].rule == 'type_integer'


def test_empty_value_in_non_nullable_column_is_not_null():
    schema = Schema(columns=(ColumnSpec(name='id', type='integer'),))
    violations = validate(_table(['id'], [{'id': ''}]), schema)
    assert [v.rule for v in violations] == ['not_null']


def test_load_schema_rejects_unknown_type(tmp_path):
    path = tmp_path / 'schema.json'
    path.write_text(json.dumps({'columns': [{'name': 'x', 'type': 'float'}]}), encoding='utf-8')
    with pytest.raises(AuditError) as exc:
        load_schema(path)
    assert exc.value.code == ExitCode.SCHEMA
