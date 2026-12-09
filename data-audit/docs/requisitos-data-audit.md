# data-audit: requisitos, critérios de aceitação e MVP

Fonte: SPEC.md (raiz do projeto). Este documento não altera o SPEC; ele detalha e prioriza.

## Objetivo
Ferramenta CLI em Python (somente biblioteca padrão) para auditar e normalizar dados tabulares locais em CSV, JSON (lista de objetos) e SQLite, gerando relatório JSON e resumo Markdown.

## Requisitos funcionais

### RF1 Entrada e leitura (Prioridade: MVP)
- RF1.1 Ler CSV, JSON (lista de objetos) e SQLite (tabela ou consulta selecionada por flag).
- RF1.2 Ler UTF-8; se falhar, usar Latin-1 como fallback seguro e registrar o encoding usado.
- RF1.3 Erros claros com código de saída diferente de zero para: arquivo vazio, JSON malformado, tabela ou coluna inexistente, arquivo inexistente.

**Critérios de aceitação**
- CA1.1: dado um CSV UTF-8 válido, a leitura retorna todas as linhas com cabeçalho correto.
- CA1.2: dado um CSV em Latin-1 com acentos, a leitura retorna os acentos corretos e o relatório indica o fallback.
- CA1.3: arquivo de zero bytes retorna código de saída != 0 e mensagem que cita o arquivo.
- CA1.4: JSON malformado retorna código != 0 com posição do erro.
- CA1.5: tabela SQLite inexistente retorna código != 0 citando o nome solicitado.

### RF2 Validação de esquema (MVP)
- RF2.1 Carregar esquema de arquivo JSON; se ausente, usar esquema padrão embutido.
- RF2.2 Esquema define colunas obrigatórias, tipo (string, inteiro, decimal, booleano, data) e regras de nulidade/formato.
- RF2.3 Violações são registradas por linha, sem abortar a auditoria; só erros estruturais de leitura abortam.

**Critérios de aceitação**
- CA2.1: coluna obrigatória ausente gera erro estrutural com código != 0.
- CA2.2: valor não inteiro em coluna inteiro gera violação na linha correspondente e a auditoria continua.
- CA2.3: cada violação contém número da linha, coluna, regra violada.

### RF3 Detecção e normalização (MVP para nomes e códigos; endereços em fase 2)
- RF3.1 Nomes: detectar espaços duplicados, caixa inconsistente, caracteres inválidos e dígitos inesperados; normalizar trim, espaçamento e capitalização conforme regra configurável.
- RF3.2 Endereços: detectar campos ausentes, abreviações inconsistentes e formatação irregular; normalizar de forma determinística.
- RF3.3 Códigos: validar formato/padrão, detectar zeros à esquerda perdidos e caracteres estranhos; normalizar quando aplicável.

**Critérios de aceitação**
- CA3.1: 'Ana  Silva' (espaço duplo) é detectado e normalizado para 'Ana Silva' quando a regra estiver ativa.
- CA3.2: normalização aplicada duas vezes produz o mesmo resultado (idempotência).
- CA3.3: código '00123' perdido como '123' é sinalizado quando o padrão exige 5 dígitos.

### RF4 Saídas e relatórios (MVP)
- RF4.1 Gerar relatório JSON estruturado e resumo Markdown com métricas gerais, contagem de inconsistências por tipo/campo e exemplos de registros problemáticos.
- RF4.2 Exportação opcional de cópia normalizada (CSV ou JSON) sem alterar o arquivo de entrada.

**Critérios de aceitação**
- CA4.1: o relatório JSON contém total de registros, total de violações e contagens por tipo e campo.
- CA4.2: o hash do arquivo de entrada é idêntico antes e depois da execução.
- CA4.3: a exportação só é gerada quando solicitada por flag.

### RF5 Testes (MVP)
- RF5.1 Suíte pytest cobrindo CSV, JSON, SQLite e bordas: vazio, colunas a mais/a menos, None, acentos, zeros à esquerda, falhas de esquema, geração de relatório.
- RF5.2 Testes rápidos, isolados e determinísticos (sem rede, sem estado compartilhado).

**Critérios de aceitação**
- CA5.1: `pytest -q` passa sem rede e sem arquivos fora de diretórios temporários.
- CA5.2: execuções repetidas produzem o mesmo resultado.

## Restrições
- Módulos: readers.py, schema.py, normalizers.py, reporter.py, cli.py em src/data_audit/.
- Tipagem estática limpa; funções pequenas.
- Somente biblioteca padrão.
- Entry point `data-audit` declarado em pyproject.toml.

## Priorização e MVP
**MVP (fase 1):** RF1 completo para CSV e JSON; RF2 com esquema padrão embutido; RF3.1 e RF3.3; RF4.1 (JSON e Markdown); RF5 básico; entry point.
**Fase 2:** leitura SQLite (RF1), RF3.2 endereços, RF4.2 exportação, esquema por arquivo JSON externo se não entrar no MVP.

Observação: a ordem acima é recomendação do PM; a fase 2 pode subir de prioridade se o uso real exigir SQLite.

## Pendências e ambiguidades do SPEC
1. Regras de capitalização e espaçamento 'configuráveis': falta definir o formato dessa configuração.
2. Lista de abreviações de endereço (ex.: 'Av.', 'Rua'): não definida; precisa de tabela padrão.
3. Padrão de códigos: não definido quais formatos ou tamanhos são válidos.
4. Formato do esquema JSON: não especificado (chaves, nomes de regras).
5. Sintaxe da flag de tabela/consulta SQLite: não definida.
6. Comportamento com cabeçalho duplicado ou coluna sem nome: não definido.
7. Formato da exportação normalizada (CSV ou JSON): escolha entre os dois não feita; precisa de decisão.
8. pyproject.toml não existe no projeto atual; precisa ser criado.
9. Não há validação executada: este documento é análise textual, sem testes ou verificação de código.
