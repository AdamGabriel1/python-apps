# ADR-0003: Formato do esquema e da configuração de normalização

Status: Proposto (resolve pendências 1 a 4 do PM)

## Decisão
Esquema (`--schema arquivo.json`; sem a flag usa `default_schema()` embutido):
```json
{"columns": [
  {"name": "nome", "type": "string", "kind": "name", "required": true, "nullable": false},
  {"name": "codigo", "type": "string", "kind": "code", "code_width": 5, "pattern": "[0-9]{5}"}
]}
```
- Tipos: string, integer, decimal, boolean, date (ISO 8601 `YYYY-MM-DD`). Chaves de tipo em inglês no JSON para estabilidade; o SPEC lista os nomes em português e o mapeamento é direto.
- `pattern` usa `re.fullmatch`. Chave desconhecida ou tipo inválido: AuditError(SCHEMA).
- Códigos devem ser tratados como string, nunca convertidos para int, para preservar zeros à esquerda. Perda de zeros é detectada quando o valor é só dígitos, tem menos de `code_width` e `zfill(code_width)` satisfaz o padrão.
- O esquema padrão embutido é mínimo e genérico (sem colunas obrigatórias). Quais colunas devem ser tratadas como nome, endereço ou código vem do esquema do usuário. Sem esquema, só se faz leitura e relatório estrutural; isso restringe o valor do uso sem esquema e deve ser confirmado pelo PM.

Configuração de normalização (`--config arquivo.json`, opcional): `case` (title|upper|lower|keep), `strip`, `collapse_spaces`, `address_abbreviations` (mapa que sobrescreve ou estende o padrão embutido).

## Regras determinísticas
- Normalização de nome: strip, colapsar espaços, aplicar `case`. Partículas (de, da, do, dos, das, e) ficam minúsculas em `title`. Lista de partículas é suposição de domínio PT-BR a confirmar.
- Endereço: strip, colapsar espaços, normalizar pontuação, trocar abreviações por forma canônica via tabela (comparação case-insensitive, sem depender de locale).
- Todas as funções são idempotentes e testadas por `f(f(x)) == f(x)`.

## Consequências
+ Declarativo, sem DSL nova, só stdlib (json, re).
- Tabela de abreviações padrão é pequena e precisa de revisão do PM.
