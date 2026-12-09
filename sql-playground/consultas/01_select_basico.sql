-- SELECT básico com filtro e ordenação.
-- Clientes de Maués, do mais antigo para o mais recente.
SELECT nome, criado_em
FROM clientes
WHERE cidade = 'Maués'
ORDER BY criado_em;
