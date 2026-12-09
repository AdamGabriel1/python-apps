# ADR-0001: Estrutura modular e direção de dependências

Status: Proposto

## Contexto
O SPEC exige readers, schema, normalizers, reporter e cli, só com biblioteca padrão, tipagem limpa e testes rápidos.

## Decisão
- Manter os 5 módulos do SPEC e adicionar `models.py` (dataclasses frozen), `errors.py` (AuditError e ExitCode) e `auditor.py` (caso de uso sem I/O).
- Núcleo (models, errors, normalizers, auditor) sem I/O. I/O fica em readers, reporter e cli.
- cli é a única raiz de composição; `main(argv: Sequence[str] | None = None) -> int`.
- pyproject.toml com layout `src/`, `requires-python >= 3.10`, script `data-audit = data_audit.cli:main`, sem dependências de runtime; `pytest` apenas como extra de desenvolvimento. O mínimo de Python é suposição minha (uso de `X | Y` em tipos); confirmar.
- Tipagem verificável com mypy strict como meta, mas mypy não é dependência obrigatória.

## Alternativas
- Só os 5 módulos: modelos ficariam em schema ou readers e criariam importação circular com reporter.
- Classes com herança por tipo de leitor: mais cerimônia; funções por formato bastam.

## Consequências
+ Normalização e auditoria testáveis sem arquivos. Trocar o formato de entrada não afeta as regras.
- Três módulos além do SPEC; ainda cabe na restrição de módulos coesos, que não proíbe extras.
