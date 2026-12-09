import pytest

from data_audit.auditor import audit
from data_audit.errors import AuditError, ExitCode
from data_audit.models import ColumnSpec, NormalizeConfig, Schema, Table
from data_audit.normalizers import (
    detect_code_issues,
    detect_name_issues,
    normalize_code,
    normalize_name,
)
from data_audit.reporter import build_report
from data_audit.schema import validate


def _cfg() -> NormalizeConfig:
    return NormalizeConfig(address_abbreviations={})


def _table(columns, rows) -> Table:
    return Table(
        columns=tuple(columns),
        rows=tuple(rows),
        source='memoria',
        encoding='utf-8',
        row_issues=(),
    )


def test_ca31_espaco_duplo_em_nome_e_detectado_e_normalizado():
    assert 'double_space' in detect_name_issues('Ana  Silva')
    assert normalize_name('Ana  Silva', _cfg()) == 'Ana Silva'


def test_ca32_normalizacao_de_nome_e_idempotente():
    uma_vez = normalize_name('  ana   SILVA ', _cfg())
    assert normalize_name(uma_vez, _cfg()) == uma_vez


def test_ca33_codigo_com_zeros_perdidos_e_sinalizado():
    assert 'lost_leading_zeros' in detect_code_issues('123', 5, None)


def test_normalize_code_e_idempotente():
    uma_vez = normalize_code('123', 5)
    assert normalize_code(uma_vez, 5) == uma_vez


def test_ca21_coluna_obrigatoria_ausente_gera_erro_estrutural():
    schema = Schema(columns=(ColumnSpec(name='id', type='integer'),))
    table = _table(['nome'], [{'nome': 'Ana'}])
    with pytest.raises(AuditError) as exc:
        validate(table, schema)
    assert exc.value.code == ExitCode.SCHEMA
    assert 'id' in exc.value.message


def test_ca22_valor_nao_inteiro_gera_violacao_na_linha_e_nao_aborta():
    schema = Schema(columns=(ColumnSpec(name='idade', type='integer'),))
    table = _table(
        ['idade'],
        [{'idade': '10'}, {'idade': 'abc'}, {'idade': '7'}],
    )
    violacoes = validate(table, schema)
    assert len(violacoes) == 1
    assert violacoes[0].row == 2
    assert violacoes[0].column == 'idade'


def test_ca23_violacao_contem_regra_preenchida():
    schema = Schema(columns=(ColumnSpec(name='idade', type='integer'),))
    table = _table(['idade'], [{'idade': 'abc'}])
    violacoes = validate(table, schema)
    assert violacoes[0].rule


def test_ca41_relatorio_tem_totais_e_contagens_por_campo():
    schema = Schema(columns=(ColumnSpec(name='idade', type='integer'),))
    table = _table(['idade'], [{'idade': 'abc'}, {'idade': '1'}])
    resultado = audit(table, schema, _cfg())
    relatorio = build_report(resultado)
    assert relatorio['total_records'] == 2
    assert relatorio['total_violations'] == len(resultado.violations) == 1
    assert 'by_rule' in relatorio
    # Verificacao fraca: assume by_column como dicionario; confirmar no codigo.
    assert 'idade' in relatorio['by_column']


def test_relatorio_e_deterministico():
    schema = Schema(columns=(ColumnSpec(name='idade', type='integer'),))
    table = _table(['idade'], [{'idade': 'abc'}])
    resultado = audit(table, schema, _cfg())
    assert build_report(resultado) == build_report(resultado)
