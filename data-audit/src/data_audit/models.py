from __future__ import annotations

from dataclasses import dataclass, field
from typing import Literal, Mapping

Cell = str | int | float | bool | None
Row = dict[str, Cell]
ColumnType = Literal['string', 'integer', 'decimal', 'boolean', 'date']
ColumnKind = Literal['name', 'address', 'code', 'plain']
CaseMode = Literal['title', 'upper', 'lower', 'keep']

DEFAULT_ABBREVIATIONS: dict[str, str] = {'av': 'Av.', 'avenida': 'Av.', 'r': 'R.', 'rua': 'R.'}


@dataclass(frozen=True)
class Violation:
    row: int
    column: str | None
    rule: str
    message: str
    value: Cell = None


@dataclass(frozen=True)
class Table:
    columns: tuple[str, ...]
    rows: tuple[Row, ...]
    source: str
    encoding: str | None
    row_issues: tuple[Violation, ...] = ()


@dataclass(frozen=True)
class ColumnSpec:
    name: str
    type: ColumnType
    required: bool = True
    nullable: bool = False
    pattern: str | None = None
    kind: ColumnKind = 'plain'
    code_width: int | None = None


@dataclass(frozen=True)
class Schema:
    columns: tuple[ColumnSpec, ...]


@dataclass(frozen=True)
class NormalizeConfig:
    case: CaseMode = 'title'
    collapse_spaces: bool = True
    strip: bool = True
    address_abbreviations: Mapping[str, str] = field(default_factory=lambda: dict(DEFAULT_ABBREVIATIONS))


@dataclass(frozen=True)
class AuditResult:
    table: Table
    violations: tuple[Violation, ...]
    normalized_rows: tuple[Row, ...]
    encoding: str | None
