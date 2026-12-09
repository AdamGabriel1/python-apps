import hashlib
import json
from pathlib import Path

from data_audit.cli import main
from data_audit.errors import ExitCode


def _write(path: Path, text: str) -> Path:
    path.write_text(text, encoding='utf-8')
    return path


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def test_missing_input_file_returns_input_error(tmp_path: Path) -> None:
    missing = tmp_path / 'nao_existe.csv'
    code = main([str(missing), '--out-dir', str(tmp_path / 'out')])
    assert code == int(ExitCode.INPUT)


def test_zero_byte_csv_returns_input_error(tmp_path: Path) -> None:
    empty = _write(tmp_path / 'vazio.csv', '')
    code = main([str(empty), '--out-dir', str(tmp_path / 'out')])
    assert code == int(ExitCode.INPUT)


def test_malformed_config_json_returns_usage_error(tmp_path: Path) -> None:
    data = _write(tmp_path / 'dados.csv', 'nome\nAna\n')
    config = _write(tmp_path / 'config.json', '{nao-json')
    code = main([str(data), '--config', str(config), '--out-dir', str(tmp_path / 'out')])
    assert code == int(ExitCode.USAGE)


def test_config_that_is_not_an_object_returns_usage_error(tmp_path: Path) -> None:
    data = _write(tmp_path / 'dados.csv', 'nome\nAna\n')
    config = _write(tmp_path / 'config.json', '[1, 2]')
    code = main([str(data), '--config', str(config), '--out-dir', str(tmp_path / 'out')])
    assert code == int(ExitCode.USAGE)


def test_missing_required_column_in_schema_returns_schema_error(tmp_path: Path) -> None:
    data = _write(tmp_path / 'dados.csv', 'nome\nAna\n')
    schema_doc = {'columns': [{'name': 'email', 'type': 'string'}]}
    schema = _write(tmp_path / 'schema.json', json.dumps(schema_doc))
    code = main([str(data), '--schema', str(schema), '--out-dir', str(tmp_path / 'out')])
    assert code == int(ExitCode.SCHEMA)


def test_violation_does_not_abort_and_exits_ok_without_flag(tmp_path: Path) -> None:
    data = _write(tmp_path / 'dados.csv', 'idade\n30\nabc\n')
    schema_doc = {'columns': [{'name': 'idade', 'type': 'integer'}]}
    schema = _write(tmp_path / 'schema.json', json.dumps(schema_doc))
    out = tmp_path / 'out'
    code = main([str(data), '--schema', str(schema), '--out-dir', str(out)])
    assert code == int(ExitCode.OK)
    report = json.loads((out / 'dados.report.json').read_text(encoding='utf-8'))
    assert report['total_violations'] >= 1
    assert report['total_records'] == 2


def test_fail_on_violations_flag_returns_violations_code(tmp_path: Path) -> None:
    data = _write(tmp_path / 'dados.csv', 'idade\n30\nabc\n')
    schema_doc = {'columns': [{'name': 'idade', 'type': 'integer'}]}
    schema = _write(tmp_path / 'schema.json', json.dumps(schema_doc))
    code = main([
        str(data),
        '--schema', str(schema),
        '--out-dir', str(tmp_path / 'out'),
        '--fail-on-violations',
    ])
    assert code == int(ExitCode.VIOLATIONS)


def test_export_is_written_only_when_flag_is_given(tmp_path: Path) -> None:
    data = _write(tmp_path / 'dados.csv', 'nome\nAna  Silva\n')
    export = tmp_path / 'normalizado.csv'
    out = tmp_path / 'out'

    assert main([str(data), '--out-dir', str(out)]) == int(ExitCode.OK)
    assert not export.exists()

    assert main([str(data), '--out-dir', str(out), '--export', str(export)]) == int(ExitCode.OK)
    assert export.is_file()


def test_input_file_is_not_modified(tmp_path: Path) -> None:
    data = _write(tmp_path / 'dados.csv', 'nome\nAna  Silva\n')
    before = _sha256(data)
    export = tmp_path / 'normalizado.csv'
    main([str(data), '--out-dir', str(tmp_path / 'out'), '--export', str(export)])
    assert _sha256(data) == before
