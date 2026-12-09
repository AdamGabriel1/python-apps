import hashlib
import json

from data_audit.cli import main
from data_audit.errors import ExitCode


def _sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _schema(tmp_path):
    schema = tmp_path / 'schema.json'
    schema.write_text(json.dumps({'columns': [
        {'name': 'nome', 'type': 'string', 'kind': 'name'},
        {'name': 'codigo', 'type': 'string', 'kind': 'code', 'code_width': 5},
    ]}), encoding='utf-8')
    return schema


def _input(tmp_path):
    src = tmp_path / 'clientes.csv'
    src.write_text('nome,codigo\nAna  Silva,00123\nBruno,123\n', encoding='utf-8')
    return src


def test_cli_writes_reports_and_keeps_input_unchanged(tmp_path):
    src = _input(tmp_path)
    out = tmp_path / 'out'
    before = _sha256(src)
    code = main([str(src), '--schema', str(_schema(tmp_path)), '--out-dir', str(out)])
    assert code == ExitCode.OK
    report = json.loads((out / 'clientes.report.json').read_text(encoding='utf-8'))
    assert report['total_records'] == 2
    assert report['by_rule'] == {'double_space': 1, 'lost_leading_zeros': 1}
    assert (out / 'clientes.report.md').is_file()
    assert _sha256(src) == before


def test_fail_on_violations_returns_one(tmp_path):
    src = _input(tmp_path)
    code = main([str(src), '--schema', str(_schema(tmp_path)), '--out-dir', str(tmp_path / 'o'), '--fail-on-violations'])
    assert code == ExitCode.VIOLATIONS


def test_export_is_not_written_without_flag(tmp_path):
    src = _input(tmp_path)
    main([str(src), '--out-dir', str(tmp_path / 'o')])
    assert not any(tmp_path.rglob('*normalizado*'))


def test_export_refuses_to_overwrite_input(tmp_path):
    src = _input(tmp_path)
    code = main([str(src), '--out-dir', str(tmp_path / 'o'), '--export', str(src)])
    assert code == ExitCode.USAGE
    assert 'Ana  Silva' in src.read_text(encoding='utf-8')


def test_empty_file_returns_input_exit_code(tmp_path):
    src = tmp_path / 'vazio.csv'
    src.write_bytes(b'')
    assert main([str(src), '--out-dir', str(tmp_path / 'o')]) == ExitCode.INPUT


def test_table_and_query_are_mutually_exclusive(tmp_path):
    src = _input(tmp_path)
    assert main([str(src), '--table', 'a', '--query', 'b']) == ExitCode.USAGE
