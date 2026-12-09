import json
import sqlite3

import pytest

from data_audit.errors import AuditError, ExitCode
from data_audit.readers import read_table


def test_utf8_csv_returns_header_and_rows(tmp_path):
    path = tmp_path / 'a.csv'
    path.write_text('nome,codigo\nAna,001\nBruno,002\n', encoding='utf-8')
    table = read_table(path)
    assert table.columns == ('nome', 'codigo')
    assert len(table.rows) == 2
    assert table.rows[0] == {'nome': 'Ana', 'codigo': '001'}
    assert table.encoding == 'utf-8'


def test_latin1_csv_falls_back_and_keeps_accents(tmp_path):
    path = tmp_path / 'b.csv'
    path.write_bytes('nome\nJosé\n'.encode('latin-1'))
    table = read_table(path)
    assert table.rows[0]['nome'] == 'José'
    assert table.encoding == 'latin-1'


def test_zero_byte_file_is_input_error_citing_file(tmp_path):
    path = tmp_path / 'vazio.csv'
    path.write_bytes(b'')
    with pytest.raises(AuditError) as exc:
        read_table(path)
    assert exc.value.code == ExitCode.INPUT
    assert 'vazio.csv' in exc.value.message


def test_csv_rows_with_wrong_column_count_are_reported_not_fatal(tmp_path):
    path = tmp_path / 'c.csv'
    path.write_text('a,b\n1,2,3\n4\n', encoding='utf-8')
    table = read_table(path)
    assert [issue.rule for issue in table.row_issues] == ['column_count', 'column_count']
    assert table.row_issues[0].row == 1
    assert table.rows[1]['b'] is None


def test_duplicate_csv_header_is_input_error(tmp_path):
    path = tmp_path / 'd.csv'
    path.write_text('a,a\n1,2\n', encoding='utf-8')
    with pytest.raises(AuditError) as exc:
        read_table(path)
    assert exc.value.code == ExitCode.INPUT


def test_malformed_json_reports_line(tmp_path):
    path = tmp_path / 'e.json'
    path.write_text('[{"a": 1},\n{"a": }]', encoding='utf-8')
    with pytest.raises(AuditError) as exc:
        read_table(path)
    assert exc.value.code == ExitCode.INPUT
    assert 'linha 2' in exc.value.message


def test_json_must_be_list_of_objects(tmp_path):
    path = tmp_path / 'f.json'
    path.write_text(json.dumps({'a': 1}), encoding='utf-8')
    with pytest.raises(AuditError) as exc:
        read_table(path)
    assert exc.value.code == ExitCode.INPUT


def test_sqlite_table_is_read(tmp_path):
    db = tmp_path / 'base.db'
    conn = sqlite3.connect(db)
    conn.execute('CREATE TABLE clientes (id INTEGER, nome TEXT)')
    conn.execute("INSERT INTO clientes VALUES (1, 'Ana')")
    conn.commit()
    conn.close()
    table = read_table(db, sqlite_table='clientes')
    assert table.columns == ('id', 'nome')
    assert table.rows == ({'id': 1, 'nome': 'Ana'},)


def test_sqlite_missing_table_cites_requested_name(tmp_path):
    db = tmp_path / 'base.db'
    conn = sqlite3.connect(db)
    conn.execute('CREATE TABLE clientes (id INTEGER)')
    conn.commit()
    conn.close()
    with pytest.raises(AuditError) as exc:
        read_table(db, sqlite_table='fornecedores')
    assert exc.value.code == ExitCode.INPUT
    assert 'fornecedores' in exc.value.message
