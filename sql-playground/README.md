# SQL Playground

Ambiente para estudar SQL com SQLite: banco de exemplo, consultas comentadas, exercícios com correção automática e um prompt interativo. Usa só o Python 3 e o módulo `sqlite3`.

## Como usar

```sh
python3 playground.py ensaio                     # prompt sobre o banco de exemplo
python3 playground.py exercicios                 # lista os exercícios
python3 playground.py exercicio 01 "SELECT ..."   # confere sua resposta com o gabarito
python3 playground.py consultas                  # roda as consultas comentadas
python3 -m unittest -v                           # testes
```

No prompt (`ensaio`):

- `.tabelas` lista as tabelas.
- `.esquema pedidos` mostra o `CREATE TABLE`.
- `.plano SELECT ...` mostra o plano de execução (`EXPLAIN QUERY PLAN`), útil para entender índices e JOINs.
- `sair` encerra.

## O banco de exemplo

Loja fictícia com quatro tabelas: `clientes`, `produtos`, `pedidos` e `itens_pedido`. Está em `sql/schema.sql` (com chaves estrangeiras, `CHECK` e chave composta) e `sql/seed.sql` (dados).

## Exercícios

Cada exercício tem o enunciado em `exercicios/NN_nome.md` e o gabarito em `exercicios/NN_nome.sql`. O verificador compara **o resultado**, não o texto da consulta, então há mais de uma resposta certa. A ordem das linhas não importa.

Tente antes de olhar o gabarito.

## Consultas comentadas

`consultas/` tem consultas numeradas, do básico ao avançado:

1. `SELECT` com filtro e `ORDER BY`
2. `JOIN`
3. `GROUP BY` e `HAVING`
4. Subconsulta com `NOT IN`
5. CTE e função de janela (`RANK`)
6. `LEFT JOIN` com contagem de quem não tem correspondência
7. CTE recursiva gerando os meses do ano

## Licença

MIT. Veja [LICENSE](LICENSE).
