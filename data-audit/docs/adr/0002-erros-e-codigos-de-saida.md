# ADR-0002: Erros estruturais vs violações e códigos de saída

Status: Proposto

## Contexto
O SPEC pede erros claros com saída != 0 para falhas estruturais, e que violações por linha não abortem a auditoria.

## Decisão
- Duas categorias:
  1. Erro estrutural: levanta `AuditError(code, message)`. Cobre arquivo inexistente, vazio, JSON malformado (mensagem com linha e coluna), JSON que não é lista de objetos, tabela/coluna SQLite inexistente, cabeçalho duplicado ou vazio, coluna obrigatória ausente, esquema inválido.
  2. Violação: `Violation(row, column, rule, message, value)` acumulada, sem exceção. Inclui valor com tipo errado, nulo proibido, formato, linha CSV com colunas a mais ou a menos (regra `column_count`, a linha segue sem os campos faltantes) e inconsistências de nome, endereço e código.
- Somente `cli.main` converte AuditError em exit code e escreve a mensagem em stderr. Nenhum outro módulo chama `sys.exit`.
- Códigos: 0 OK; 1 violações (apenas com `--fail-on-violations`); 2 uso; 3 entrada; 4 esquema.
- Mensagens sempre citam o recurso (caminho, tabela ou coluna).

## Consequências
+ Comportamento previsível e testável por código de saída.
- Exit 0 com violações pode surpreender em CI; mitigado pela flag.
