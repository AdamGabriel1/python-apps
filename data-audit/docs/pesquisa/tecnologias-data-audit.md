# data-audit: pesquisa de tecnologias

Escopo: verificar se a biblioteca padrão do Python cobre os requisitos do SPEC.md, sem dependências externas de runtime, e se as escolhas são compatíveis com o pyproject.toml, o CI e o Dockerfile existentes.

Status: análise textual. Este agente não tem ferramenta de consulta web nem acesso à documentação oficial nesta sessão. As APIs citadas vêm de conhecimento geral e NÃO foram conferidas na versão alvo. Nada foi executado (nem pytest, nem compileall, nem build de wheel, nem docker build). Itens marcados como 'a verificar' precisam de teste pequeno antes da implementação.

## 1. Comparação de módulos da biblioteca padrão

| Necessidade | Módulo candidato | Avaliação | Situação |
|---|---|---|---|
| Parsing CSV | csv | `DictReader` cobre leitura por cabeçalho. Parâmetros `restkey` (campos extras) e `restval` (campos faltantes) tratam linhas irregulares. | A verificar o comportamento exato com linhas curtas e longas. |
| JSON | json | Cobre lista de objetos. `JSONDecodeError` expõe `msg`, `pos`, `lineno` e `colno`, úteis para RF1.3 / CA1.4. | A verificar os atributos na versão alvo. |
| SQLite | sqlite3 | Leitura e consulta parametrizada. Abertura somente leitura via URI `file:...?mode=ro` com `uri=True`. | A verificar o suporte a URI na versão do Python da imagem (3.12.7). |
| Regex | re | `fullmatch` e substituições para nomes, endereços e códigos. | Previsto. |
| Tipos e modelos imutáveis | dataclasses, typing | `dataclass(frozen=True)`, `Literal`, `Mapping`. Uniões `X | None` em anotações exigem Python 3.10+. | Previsto. |
| Caminhos | pathlib | Leitura, escrita e hash. | Previsto. |
| Hash do arquivo (CA4.2) | hashlib | SHA-256 em leitura binária. | Previsto. |
| CLI | argparse | `add_mutually_exclusive_group` para `--table` e `--query`. | Previsto. |
| Testes | pytest | Não é stdlib. Única dependência externa de desenvolvimento, exigida pelo SPEC. CI fixa `pytest==8.3.3`. | Versão fixada no CI; instalação no ambiente local não verificada. |
| Tipagem estática | mypy ou pyright | Ferramenta de checagem, não de runtime. | Não definida no SPEC nem no CI; decisão pendente. |

## 2. Compatibilidade com o projeto existente

- `pyproject.toml`: `requires-python >=3.10` e `dependencies = []`. Compatível com a regra de somente stdlib em runtime.
- CI (`.github/workflows/ci.yml`): matriz Python 3.10 e 3.12. A escolha de 3.10 como mínimo é consistente com a matriz. Pip fixado em 24.2 e pytest em 8.3.3.
- Dockerfile: imagem base `python:3.12.7-slim-bookworm`, versão fixa. Compatível com a stdlib escolhida. O build usa `pip wheel` a partir do `pyproject.toml`, então o entry point `data-audit` precisa existir nele.
- `scripts/gate.py` e `team.toml` (validation_commands) existem, mas o conteúdo de `scripts/gate.py` não foi lido nesta pesquisa.

## 3. Pontos de atenção

- Latin-1 aceita qualquer sequência de bytes, então o fallback pode mascarar outros encodings. Mitigação prevista: registrar o encoding usado no relatório (CA1.2).
- Escrita de CSV exige `newline=''` para não duplicar quebras de linha no Windows. Escrita de JSON deve usar `ensure_ascii=False` para preservar acentos. A confirmar nos testes.
- Em SQLite, a garantia de somente leitura deve vir do modo da conexão (`mode=ro`), não de filtro textual da consulta.
- Consulta SQL livre via `--query` pode conter escrita; com `mode=ro` o SQLite recusa escrita, mas o comportamento de erro deve ser testado.
- Regras de nome baseadas em caracteres são heurísticas e geram falsos positivos com nomes não latinos.

## 4. Conflito de escopo conhecido

O SPEC pede SQLite, mas os requisitos do PM (docs/requisitos-data-audit.md) colocam SQLite na fase 2. Esta pesquisa assume que SQLite entra no escopo, porque o SPEC é a fonte primária. Decisão final cabe ao usuário.

## 5. Incertezas declaradas

- Não consultei a documentação oficial de Python 3.10 nem de 3.12 nesta sessão.
- Nenhum atributo ou parâmetro citado foi testado em execução.
- Ferramenta de tipagem estática não definida.
- Não verifiquei se `pip install .` com o layout `src/` funciona no ambiente local; o CI é o primeiro lugar onde isso será checado.

## 6. Recomendação

- Usar somente stdlib em runtime.
- Confirmar a ferramenta de checagem estática (mypy ou pyright) antes de implementar.
- Antes de depender das APIs marcadas como 'a verificar', escrever testes pequenos: linhas irregulares no DictReader, atributos de JSONDecodeError, URI `mode=ro` no sqlite3.
- Executar `python3 -m compileall -q src tests` e `pytest -q` somente quando houver implementação; até lá, nenhum resultado de validação é afirmado.
