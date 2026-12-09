# ADR-0006: Escopo do MVP inclui SQLite, endereços e exportação

Status: Proposto (a confirmar pelo usuário)

## Contexto
O SPEC.md lista CSV, JSON e SQLite como entradas obrigatórias (RF1), normalização de endereços (RF3) e exportação opcional (RF4). O documento docs/requisitos-data-audit.md, elaborado pelo PM, move SQLite, endereços e exportação para uma "fase 2". Isso conflita com o SPEC, que não prevê fases.

## Decisão
O SPEC prevalece sobre a priorização do PM. A entrega única cobre CSV, JSON, SQLite, nomes, endereços, códigos, relatório JSON/Markdown e exportação. A ordem de implementação interna (não de escopo) é:
1. errors, models
2. normalizers (nomes, códigos, endereços) e schema
3. readers (CSV e JSON, depois SQLite)
4. auditor, reporter, cli
5. pyproject.toml com o entry point `data-audit = data_audit.cli:main`

A arquitetura em docs/arquitetura-data-audit.md não muda, porque os módulos e contratos já contemplam SQLite (`sqlite_table`/`sqlite_query`), endereços e exportação.

## Consequências
- Nenhum item do SPEC fica fora da entrega.
- Se o usuário preferir faseamento, basta adiar a implementação de SQLite, endereços e exportação. Os contratos continuam válidos.
- Risco: o escopo maior aumenta a superfície de testes. Mitigação: SQLite com banco temporário em tmp_path e normalizers puros e parametrizados.

## Pendência
Confirmar com o usuário. Este ADR não foi validado contra o conteúdo dos ADRs 0001 a 0005.
