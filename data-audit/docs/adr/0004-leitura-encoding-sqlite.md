# ADR-0004: Estratégia de leitura (encoding, JSON, SQLite)

Status: Proposto (resolve pendências 5 e 6)

## Decisão
- Seleção do leitor pela extensão (.csv, .json, .db/.sqlite/.sqlite3); extensão desconhecida é AuditError(INPUT).
- Encoding: tentar `utf-8-sig`; em `UnicodeDecodeError`, reler como `latin-1` (nunca falha). `Table.encoding` guarda o usado e o relatório o informa.
- Arquivo de zero bytes: AuditError(INPUT) citando o arquivo. CSV só com cabeçalho é válido, com 0 registros.
- CSV: `csv.reader`; string vazia vira `None`. Linha com número de campos diferente do cabeçalho gera `Violation(rule='column_count')` em `Table.row_issues`.
- JSON: deve ser lista de objetos. `JSONDecodeError` vira AuditError com `lineno:colno`. Colunas = união das chaves em ordem de primeira aparição; chave ausente vira `None`.
- SQLite: conexão `file:...?mode=ro` via `sqlite3.connect(uri=True)`. `--table NOME` (validado contra `sqlite_master`; o nome é citado com identificador escapado, nunca concatenado cru) ou `--query SQL` (somente SELECT, e o modo ro impede escrita). Exatamente uma das duas flags para banco; ausência ou ambas são erro de uso (2).
- Cabeçalho duplicado ou nome de coluna vazio: AuditError(INPUT).

## Consequências
+ Entrada nunca é modificada. Erros previsíveis.
- Leitura toda em memória. Latin-1 pode mascarar outros encodings (registrado no relatório).
- A verificação de que `--query` é SELECT é uma checagem simples e o modo somente leitura é a garantia real.
