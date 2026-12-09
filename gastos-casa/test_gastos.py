import json
import threading
import unittest
import urllib.request

from app.db import conectar
from app.servico import Conflito, Servico, ValidationError
from app.web import criar_servidor


def novo_servico():
    return Servico(conectar(":memory:"))


class ServicoTest(unittest.TestCase):
    def test_resumo_compara_com_meta(self):
        s = novo_servico()
        mercado = s.criar_categoria("mercado", 500)
        lazer = s.criar_categoria("lazer", 100)
        s.registrar_despesa(mercado["id"], "compras", 320.5, "2026-03-02")
        s.registrar_despesa(lazer["id"], "cinema", 150, "2026-03-10")
        s.registrar_despesa(lazer["id"], "outro mês", 10, "2026-04-01")

        r = s.resumo("2026-03")
        por_nome = {c["categoria"]: c for c in r["categorias"]}
        self.assertEqual(r["total"], 470.5)
        self.assertEqual(por_nome["mercado"]["saldo"], 179.5)
        self.assertFalse(por_nome["mercado"]["estourou"])
        self.assertTrue(por_nome["lazer"]["estourou"])

    def test_validacoes(self):
        s = novo_servico()
        cat = s.criar_categoria("casa")
        with self.assertRaises(ValidationError):
            s.criar_categoria("   ")
        with self.assertRaises(ValidationError):
            s.criar_categoria("casa")  # duplicada
        with self.assertRaises(ValidationError):
            s.registrar_despesa(cat["id"], "x", 0, "2026-01-01")
        with self.assertRaises(ValidationError):
            s.registrar_despesa(cat["id"], "x", 10, "2026-02-30")
        with self.assertRaises(ValidationError):
            s.despesas_do_mes("2026/01")
        with self.assertRaises(LookupError):
            s.registrar_despesa(999, "x", 10, "2026-01-01")


class ApiTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.servidor = criar_servidor(novo_servico(), porta=0)
        cls.url = f"http://127.0.0.1:{cls.servidor.server_address[1]}"
        threading.Thread(target=cls.servidor.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.servidor.shutdown()

    def _req(self, metodo, caminho, corpo=None):
        dados = json.dumps(corpo).encode() if corpo is not None else None
        req = urllib.request.Request(self.url + caminho, data=dados, method=metodo,
                                     headers={"Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req) as r:
                return r.status, json.loads(r.read() or b"null")
        except urllib.error.HTTPError as e:
            with e:
                return e.code, json.loads(e.read())

    def test_fluxo_pela_api(self):
        st, cat = self._req("POST", "/api/categorias", {"nome": "água", "meta": 80})
        self.assertEqual(st, 201)
        st, _ = self._req("POST", "/api/despesas", {"categoria_id": cat["id"], "descricao": "conta",
                                                  "valor": 95, "data": "2026-05-05"})
        self.assertEqual(st, 201)
        st, r = self._req("GET", "/api/resumo?mes=2026-05")
        self.assertEqual(r["categorias"][0]["estourou"], True)
        st, r = self._req("POST", "/api/despesas", {"categoria_id": cat["id"], "descricao": "",
                                                  "valor": 1, "data": "2026-05-05"})
        self.assertEqual(st, 400)

    def test_frontend_e_protecao_de_caminho(self):
        with urllib.request.urlopen(self.url + "/") as r:
            self.assertIn(b"Gastos da casa", r.read())
        st, _ = self._req("GET", "/../app/db.py")
        self.assertEqual(st, 404)


if __name__ == "__main__":
    unittest.main()


class NovosRecursosTest(unittest.TestCase):
    def setUp(self):
        self.s = novo_servico()
        self.mercado = self.s.criar_categoria("mercado", 500)

    def test_bool_nao_e_valor(self):
        with self.assertRaises(ValidationError):
            self.s.registrar_despesa(self.mercado["id"], "x", True, "2026-03-01")

    def test_editar_e_remover_despesa(self):
        d = self.s.registrar_despesa(self.mercado["id"], "arroz", 20, "2026-03-01")
        editada = self.s.atualizar_despesa(d["id"], self.mercado["id"], "arroz integral", 25.5, "2026-03-02")
        self.assertEqual(editada["descricao"], "arroz integral")
        self.assertEqual(self.s.despesas_do_mes("2026-03")[0]["valor"], 25.5)
        self.s.remover_despesa(d["id"])
        self.assertEqual(self.s.despesas_do_mes("2026-03"), [])
        with self.assertRaises(LookupError):
            self.s.remover_despesa(d["id"])

    def test_categoria_com_despesas_exige_confirmacao(self):
        self.s.registrar_despesa(self.mercado["id"], "arroz", 20, "2026-03-01")
        with self.assertRaises(Conflito):
            self.s.remover_categoria(self.mercado["id"])
        self.s.remover_categoria(self.mercado["id"], forcar=True)
        self.assertEqual(self.s.listar_categorias(), [])

    def test_exportar_csv_com_aspas_e_virgula_decimal(self):
        self.s.registrar_despesa(self.mercado["id"], 'queijo "minas"', 32.9, "2026-03-05")
        csv = self.s.exportar_csv("2026-03")
        linhas = csv.strip().split("\n")
        self.assertEqual(linhas[0], "data;categoria;descricao;valor")
        self.assertEqual(linhas[1], '2026-03-05;mercado;"queijo ""minas""";32,90')

    def test_historico_atravessa_o_ano(self):
        self.s.registrar_despesa(self.mercado["id"], "a", 10, "2025-12-01")
        self.s.registrar_despesa(self.mercado["id"], "b", 5, "2026-01-15")
        h = self.s.historico(3, "2026-01")
        self.assertEqual([x["mes"] for x in h], ["2025-11", "2025-12", "2026-01"])
        self.assertEqual([x["total"] for x in h], [0, 10, 5])

    def test_http_editar_e_apagar(self):
        servidor = criar_servidor(self.s, 0)
        threading.Thread(target=servidor.serve_forever, daemon=True).start()
        base = f"http://127.0.0.1:{servidor.server_address[1]}"
        try:
            def req(metodo, caminho, corpo=None):
                dados = json.dumps(corpo).encode() if corpo is not None else None
                r = urllib.request.Request(base + caminho, data=dados, method=metodo,
                                           headers={"Content-Type": "application/json"})
                try:
                    with urllib.request.urlopen(r, timeout=5) as resp:
                        return resp.status, resp.read()
                except urllib.error.HTTPError as e:
                    with e:
                        return e.code, e.read()

            st, corpo = req("POST", "/api/despesas", {"categoria_id": self.mercado["id"], "descricao": "pão",
                                                      "valor": 8, "data": "2026-03-03"})
            did = json.loads(corpo)["id"]
            st, _ = req("PUT", f"/api/despesas/{did}", {"categoria_id": self.mercado["id"], "descricao": "pão francês",
                                                        "valor": 9, "data": "2026-03-03"})
            self.assertEqual(st, 200)
            st, _ = req("DELETE", f"/api/despesas/{did}")
            self.assertEqual(st, 204)
            st, _ = req("DELETE", f"/api/despesas/{did}")
            self.assertEqual(st, 404)
            st, _ = req("DELETE", f"/api/despesas/abc")
            self.assertEqual(st, 400)
            req("POST", "/api/despesas", {"categoria_id": self.mercado["id"], "descricao": "x", "valor": 1, "data": "2026-03-04"})
            st, _ = req("DELETE", f"/api/categorias/{self.mercado['id']}")
            self.assertEqual(st, 409)
            st, csv = req("GET", "/api/exportar?mes=2026-03")
            self.assertEqual(st, 200)
            self.assertIn(b"2026-03-04;mercado;\"x\";1,00", csv)
        finally:
            servidor.shutdown()
            servidor.server_close()
