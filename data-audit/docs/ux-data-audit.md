# data-audit: UX (fluxos, CLI e copy)

Status: proposta revisada. Não validada com usuários reais, não executada no terminal. Itens marcados como PENDENTE dependem de decisão do PM ou de ADR.

## 1. Usuários e jornadas
- J1 Analista: audita um CSV, SQLite ou JSON e lê o resumo no terminal e o relatório Markdown.
- J2 Automação (script ou CI): precisa de código de saída confiável e de relatório em arquivo, com pouco ruído no stdout.
- J3 Usuário com erro de entrada: recebe mensagem que diz o que corrigir, sem termos técnicos.

## 2. Interface de linha de comando (proposta, a confirmar em ADR)

```
data-audit ARQUIVO [--table NOME | --query SQL] [--config CAMINHO]
           [--export CAMINHO] [--fail-on-violations]
           [--report-dir DIR] [--quiet]
```

- ARQUIVO: argumento posicional obrigatório (CSV, JSON ou SQLite).
- --table NOME e --query SQL: só para SQLite, mutuamente exclusivos (ADR-0004).
- --config CAMINHO: JSON com a configuração de normalização e, opcionalmente, o esquema (ADR-0003).
- --export CAMINHO: exporta cópia normalizada; formato pela extensão .csv ou .json (ADR-0005). Sem a flag, nada é exportado.
- --fail-on-violations: retorna código 1 se houver violações.
- --report-dir DIR: pasta dos relatórios. PENDENTE: padrão proposto `reports/`.
- --quiet: suprime o resumo no stdout; erros continuam em stderr. PENDENTE: confirmar se entra no MVP.

## 3. Fluxo principal
1. Usuário executa o comando.
2. O stdout mostra um resumo curto.
3. Os relatórios são gravados em `<report-dir>/<nome>-audit.json` e `<report-dir>/<nome>-audit.md`.

Exemplo de stdout (fase 1):
```
data-audit: clientes.csv (UTF-8)
Registros: 1.204   Violações: 37
Nomes: 12   Códigos: 25
Relatório: reports/clientes-audit.md
```
A linha de endereços só aparece quando a regra de endereço estiver ativa (fase 2).

## 4. Códigos de saída (texto para --help e documentação)
- 0: auditoria concluída.
- 1: violações encontradas (somente com --fail-on-violations).
- 2: uso inválido (opção desconhecida ou combinação proibida, como --table com --query).
- 3: erro de entrada (arquivo inexistente ou vazio, JSON malformado, tabela ou coluna inexistente).
- 4: erro de esquema (coluna obrigatória ausente ou esquema inválido).

## 5. Copy de erro
| Situação | Código | Mensagem |
|---|---|---|
| Arquivo inexistente | 3 | Não encontrei o arquivo 'X'. Confira o caminho. |
| Arquivo vazio | 3 | O arquivo 'X' está vazio. Não há dados para auditar. |
| JSON malformado | 3 | O JSON 'X' tem um erro de formatação na linha L, coluna C. Verifique vírgulas, aspas e colchetes perto desse ponto. |
| Tabela SQLite inexistente | 3 | A tabela 'X' não existe neste banco. |
| Coluna obrigatória ausente | 4 | A coluna obrigatória 'X' não existe em 'arquivo'. Corrija o cabeçalho ou o esquema. |
| --table e --query juntos | 2 | Use --table ou --query, não os dois. |
| Relatório já existe | PENDENTE | Já existe um relatório em 'X'. Use outra pasta com --report-dir ou remova o arquivo antigo. |

Mapeamento técnico: `json.JSONDecodeError.lineno` vira 'linha' e `colno` vira 'coluna'. A palavra 'JSONDecodeError' nunca aparece para o usuário.

Sobrescrita: a ferramenta não sobrescreve relatórios existentes sem aviso. PENDENTE: confirmar se a regra acima é a definitiva ou se existe uma flag de sobrescrita.

## 6. Colunas a mais ou a menos (decisão explícita, sem descarte silencioso)
- Coluna extra no cabeçalho: registrada no resumo como 'Colunas inesperadas: X'. Os dados são preservados na leitura.
- Linha com menos valores que o cabeçalho: uma violação `missing_value` por coluna afetada, com valor nulo.
- Linha com mais valores que o cabeçalho: uma violação `extra_value` com o valor registrado.
- Valor extra: não entra na exportação normalizada, mas fica listado no relatório. Copy: 'Linha 12 tem 3 valores e o cabeçalho tem 2 colunas. O valor extra X não foi exportado e está listado no relatório.'
- PENDENTE: confirmação do PM sobre não exportar o valor extra.

## 7. Resumo: métricas condicionais à fase
- Fase 1: seção 'Inconsistências de nomes e códigos'.
- Fase 2: seção 'Endereços' aparece somente quando a regra de endereço estiver ativa.
- Título geral: 'Inconsistências por tipo e campo'.

## 8. Falsos positivos em caracteres
- Copy: 'Possível caractere suspeito' (não usar 'ATENÇÃO').
- O relatório inclui a nota: 'Regras de caracteres são heurísticas e podem marcar nomes não latinos.'
- Desativação: hoje só via --config. PENDENTE: confirmar se a regra precisa de chave própria de desativação.

## 9. Texto e acessibilidade
- Prefixos textuais ('Erro:', 'Aviso:', 'Info:') em vez de depender só de cor.
- Português claro, frases curtas, sem jargão (regex, lineno, hash).
- Idioma único: pt-BR.

## 10. Pendências
- Confirmar nomes e conjunto final de flags (ADR).
- Confirmar se --quiet entra no MVP ou se é preciso saída JSON no stdout para automação.
- Definir padrão de --report-dir e regra de sobrescrita.
- Confirmar tratamento do valor extra na exportação.
- Definir como desativar a regra de caracteres sem config.
- Nenhum teste com usuários reais; nada executado no terminal.
