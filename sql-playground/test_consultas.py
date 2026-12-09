import unittest
from pathlib import Path

from playground import criar_banco, executar, listar_exercicios, verificar
from run import executar_consultas


class ConsultasTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.resultados = {nome: linhas for nome, _, linhas in executar_consultas(criar_banco())}

    def test_clientes_de_maues(self):
        self.assertEqual(len(self.resultados["01_select_basico.sql"]), 2)

    def test_join_retorna_todos_pedidos(self):
        self.assertEqual(len(self.resultados["02_join.sql"]), 5)

    def test_faturamento_acima_de_100(self):
        # Ana: 2*12.5 + 25 + 120 = 170 ; Carla: 5*12.5 + 18 = 80.5 (fora)
        self.assertEqual(self.resultados["03_agregacao.sql"], [("Ana Souza", 170.0)])

    def test_produtos_nao_vendidos(self):
        nomes = [r[0] for r in self.resultados["04_subconsulta.sql"]]
        self.assertEqual(nomes, ["Chaveiro"])

    def test_ranking_por_categoria(self):
        self.assertTrue(all(len(r) == 4 for r in self.resultados["05_cte_janela.sql"]))

    def test_left_join_inclui_quem_nao_pagou(self):
        resultado = dict(self.resultados["06_left_join.sql"])
        self.assertEqual(resultado["Ana Souza"], 2)
        self.assertEqual(resultado["Bruno Lima"], 0)  # só tem pedido cancelado

    def test_cte_recursiva_gera_doze_meses(self):
        linhas = self.resultados["07_cte_recursiva.sql"]
        self.assertEqual(len(linhas), 12)
        self.assertEqual(dict(linhas)["2025-05"], 2 * 12.5 + 25)  # pedido 1: 2 guaranás + 1 caneca


class ExerciciosTest(unittest.TestCase):
    def setUp(self):
        self.con = criar_banco()

    def test_todos_os_gabaritos_rodam(self):
        raiz = Path(__file__).resolve().parent / "exercicios"
        for numero, _ in listar_exercicios():
            gabarito = next(raiz.glob(f"{numero}_*.sql"))
            colunas, _ = executar(self.con, gabarito.read_text(encoding="utf-8"))
            self.assertTrue(colunas, numero)

    def test_resposta_correta_e_aceita_em_outra_ordem(self):
        acertou, _ = verificar(self.con, "02", "SELECT categoria, nome, preco FROM produtos WHERE preco = (SELECT MAX(preco) FROM produtos q WHERE q.categoria = produtos.categoria)")
        self.assertTrue(acertou)

    def test_resposta_errada_e_recusada(self):
        acertou, msg = verificar(self.con, "03", "SELECT nome FROM clientes")
        self.assertFalse(acertou)
        self.assertIn("diferente", msg)

    def test_sql_invalido_nao_quebra(self):
        acertou, msg = verificar(self.con, "01", "SELEC nada")
        self.assertFalse(acertou)
        self.assertIn("não roda", msg)


if __name__ == "__main__":
    unittest.main()
