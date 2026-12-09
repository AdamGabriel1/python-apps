import pytest

from data_audit.models import NormalizeConfig
from data_audit.normalizers import (
    detect_address_issues,
    detect_code_issues,
    detect_name_issues,
    normalize_address,
    normalize_code,
    normalize_name,
)

CFG = NormalizeConfig()


def test_double_space_name_is_detected_and_normalized():
    assert 'double_space' in detect_name_issues('Ana  Silva')
    assert normalize_name('Ana  Silva', CFG) == 'Ana Silva'


@pytest.mark.parametrize('value', ['Ana  Silva', '  joão da silva ', 'MARIA'])
def test_name_normalization_is_idempotent(value):
    once = normalize_name(value, CFG)
    assert normalize_name(once, CFG) == once


def test_lost_leading_zeros_is_flagged():
    assert 'lost_leading_zeros' in detect_code_issues('123', 5, None)
    assert detect_code_issues('00123', 5, None) == ()


def test_code_normalization_restores_leading_zeros():
    assert normalize_code('123', 5) == '00123'


def test_address_abbreviation_is_standardized_and_idempotent():
    once = normalize_address('avenida  brasil,10', CFG)
    assert once == 'Av. brasil, 10'
    assert normalize_address(once, CFG) == once
    assert 'inconsistent_abbreviation' in detect_address_issues('avenida  brasil,10', CFG)
