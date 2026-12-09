from __future__ import annotations

import re

from .models import NormalizeConfig

WHITESPACE_RE = re.compile(r'\s+')
DOUBLE_SPACE_RE = re.compile(r' {2,}')
SPACE_BEFORE_PUNCT_RE = re.compile(r'\s+([,.;])')
NO_SPACE_AFTER_PUNCT_RE = re.compile(r'[,;.][^\s,;.]')
NAME_INVALID_CHAR_RE = re.compile(r'[^\w\s.\'-]')
DIGIT_RE = re.compile(r'[0-9]')
NON_ALNUM_RE = re.compile(r'[^A-Za-z0-9]')
TOKEN_PUNCT = '.,;'
SPACE_AFTER_PUNCT_RE = re.compile(r'([,;])(?=[^\s,;])')


def normalize_name(value: str, cfg: NormalizeConfig) -> str:
    text = value.strip() if cfg.strip else value
    if cfg.collapse_spaces:
        text = WHITESPACE_RE.sub(' ', text)
    return _apply_case(text, cfg.case)


def detect_name_issues(value: str) -> tuple[str, ...]:
    issues: list[str] = []
    if value != value.strip():
        issues.append('edge_space')
    if DOUBLE_SPACE_RE.search(value):
        issues.append('double_space')
    if value != value.title() and value != value.upper() and value != value.lower():
        issues.append('inconsistent_case')
    if NAME_INVALID_CHAR_RE.search(value):
        issues.append('invalid_char')
    if DIGIT_RE.search(value):
        issues.append('unexpected_digit')
    return tuple(issues)


def normalize_address(value: str, cfg: NormalizeConfig) -> str:
    text = value.strip() if cfg.strip else value
    if cfg.collapse_spaces:
        text = WHITESPACE_RE.sub(' ', text)
    text = SPACE_BEFORE_PUNCT_RE.sub(r'\1', text)
    text = SPACE_AFTER_PUNCT_RE.sub(r'\1 ', text)
    abbreviations = _abbreviation_map(cfg)
    tokens: list[str] = []
    for token in text.split(' '):
        key = token.strip(TOKEN_PUNCT).lower()
        tokens.append(abbreviations[key] if key in abbreviations else token)
    return ' '.join(tokens)


def detect_address_issues(value: str, cfg: NormalizeConfig) -> tuple[str, ...]:
    if value.strip() == '':
        return ('missing',)
    issues: list[str] = []
    if DOUBLE_SPACE_RE.search(value):
        issues.append('double_space')
    if SPACE_BEFORE_PUNCT_RE.search(value) or NO_SPACE_AFTER_PUNCT_RE.search(value):
        issues.append('irregular_format')
    abbreviations = _abbreviation_map(cfg)
    for token in value.split():
        key = token.strip(TOKEN_PUNCT).lower()
        if key in abbreviations and token != abbreviations[key]:
            issues.append('inconsistent_abbreviation')
            break
    return tuple(issues)


def normalize_code(value: str, width: int | None) -> str:
    text = value.strip()
    if width is not None and _is_ascii_digits(text) and len(text) < width:
        return text.zfill(width)
    return text


def detect_code_issues(value: str, width: int | None, pattern: str | None) -> tuple[str, ...]:
    text = value.strip()
    issues: list[str] = []
    if width is not None and _is_ascii_digits(text) and len(text) < width:
        issues.append('lost_leading_zeros')
    if NON_ALNUM_RE.search(text):
        issues.append('bad_char')
    if pattern is not None and re.fullmatch(pattern, text) is None:
        issues.append('bad_format')
    return tuple(issues)


def _is_ascii_digits(text: str) -> bool:
    return text.isascii() and text.isdigit()


def _apply_case(text: str, mode: str) -> str:
    if mode == 'title':
        return text.title()
    if mode == 'upper':
        return text.upper()
    if mode == 'lower':
        return text.lower()
    return text


def _abbreviation_map(cfg: NormalizeConfig) -> dict[str, str]:
    return {key.lower(): value for key, value in cfg.address_abbreviations.items()}
