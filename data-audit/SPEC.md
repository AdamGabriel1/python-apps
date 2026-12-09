# data-audit: especificação

Crie uma ferramenta CLI em Python chamada `data-audit` (pacote `src/data_audit/` e suíte de testes em `tests/`) para auditar e normalizar dados tabulares e bancos locais em CSV, JSON e SQLite.

## Requisitos funcionais

1. Entrada e leitura
   - Aceitar arquivos CSV, JSON (lista de objetos) e bancos SQLite (selecionando tabela/consulta via flag).
   - Tratar encodings (UTF-8, Latin-1 com fallback seguro), arquivos vazios, JSON malformado ou tabelas/colunas inexistentes com erros claros e códigos de saída diferentes de zero.

2. Validação de esquema
   - Carregar uma definição declarativa de esquema (arquivo JSON simples ou configuração embutida padrão) especificando colunas obrigatórias, tipos esperados (string, inteiro, decimal, booleano, data) e regras básicas de nulidade/formato.
   - Registrar violações de esquema por linha/registro sem abortar toda a auditoria prematuramente, exceto em erros estruturais de leitura.

3. Detecção de inconsistências e normalização de campos
   - Nomes: detectar espaços duplicados, caixa inconsistente, caracteres inválidos/números inesperados; normalizar trim/espaçamento/capitalização conforme regra configurável.
   - Endereços: detectar campos ausentes, abreviações inconsistentes ou formatação irregular; normalizar espaços/pontuação/abreviações de forma determinística.
   - Códigos (identificadores numéricos/alfanuméricos): validar formato/padrão, detectar zeros à esquerda perdidos ou caracteres estranhos; normalizar formatação quando aplicável.

4. Saídas e relatórios
   - Gerar um relatório estruturado (JSON) e um resumo legível em Markdown contendo métricas gerais, contagem de inconsistências por tipo/campo e exemplos de registros problemáticos.
   - Opcionalmente exportar uma cópia normalizada (CSV ou JSON) sem mutar silenciosamente a entrada original.

5. Testes e casos de borda
   - Testes com `pytest` cobrindo CSV, JSON e SQLite, e casos de borda: arquivos vazios, linhas com colunas a mais/a menos, valores nulos/None, caracteres especiais/acentos, códigos com zeros à esquerda, falhas de esquema e geração de relatório.
   - `pytest` deve executar de forma rápida, isolada e determinística.

## Restrições de arquitetura e qualidade
- Módulos coesos: `readers.py`, `schema.py`, `normalizers.py`, `reporter.py`, `cli.py` (dentro de `src/data_audit/`).
- Tipagem estática limpa, funções pequenas, fáceis de validar com testes automatizados.
- Dependências: somente biblioteca padrão (sem pandas), para manter a ferramenta leve.
- Entry point `data-audit` declarado em `pyproject.toml`.
