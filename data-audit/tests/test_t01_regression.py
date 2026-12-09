from data_audit.models import NormalizeConfig
from data_audit.normalizers import normalize_address

CFG = NormalizeConfig()


def test_punctuation_followed_by_digit_gets_space_after_it():
    once = normalize_address('brasil,10', CFG)
    assert once == 'brasil, 10'
    assert normalize_address(once, CFG) == once
