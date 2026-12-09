# ADR-0005: Relatórios e exportação normalizada

Status: Proposto (resolve pendência 7)

## Decisão
- `--report-dir DIR` (padrão `reports/`, já ignorado no .gitignore) recebe `audit-report.json` e `audit-report.md`.
- JSON: `source`, `encoding`, `total_records`, `total_violations`, `by_rule`, `by_column`, `examples` (até N por regra, N padrão 5, `--max-examples`). Chaves ordenadas e listas ordenadas, com `json.dumps(sort_keys=True, ensure_ascii=False, indent=2)` para saída determinística. Sem timestamps no conteúdo, para manter os testes determinísticos.
- Markdown gerado a partir do dict do relatório, sem template externo.
- Exportação só com `--export CAMINHO`. Formato definido pela extensão (.csv ou .json); outra extensão é erro de uso. Se CAMINHO resolve para o mesmo arquivo da entrada, recusar com AuditError(USAGE) para não mutar a entrada. Escrita em arquivo temporário seguido de `os.replace`.
- A normalização é aplicada só às colunas com `kind` diferente de `plain`. Valores que não puderem ser normalizados com segurança permanecem inalterados e geram violação.

## Consequências
+ Entrada intacta (verificável por hash). Saída reprodutível.
- Exportar JSON a partir de CSV muda os tipos apenas se o esquema converter; por padrão exporta strings, a confirmar.
