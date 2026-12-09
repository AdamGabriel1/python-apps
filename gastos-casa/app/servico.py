"""Regras de negócio: validação, criação e resumo mensal."""

import datetime as dt
import re


class ValidationError(ValueError):
    pass


class Conflito(Exception):
    """Operação recusada porque deixaria dados órfãos ou perderia algo sem confirmação."""


def _valor_valido(valor) -> bool:
    # bool é subclasse de int em Python: True não pode passar como valor de despesa.
    return isinstance(valor, (int, float)) and not isinstance(valor, bool) and valor > 0


def _validar_despesa(descricao, valor, data):
    descricao = (descricao or "").strip()
    if not descricao:
        raise ValidationError("descrição é obrigatória")
    if not _valor_valido(valor):
        raise ValidationError("valor deve ser maior que zero")
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", data or ""):
        raise ValidationError("data deve estar no formato AAAA-MM-DD")
    try:
        dt.date.fromisoformat(data)
    except ValueError as e:
        raise ValidationError("data inexistente") from e
    return descricao


class Servico:
    def __init__(self, con):
        self.con = con

    def criar_categoria(self, nome: str, meta: float = 0) -> dict:
        nome = (nome or "").strip()
        if not nome:
            raise ValidationError("nome da categoria é obrigatório")
        if meta < 0:
            raise ValidationError("a meta não pode ser negativa")
        try:
            cur = self.con.execute("INSERT INTO categorias (nome, meta) VALUES (?, ?)", (nome, meta))
        except Exception as e:
            raise ValidationError("já existe uma categoria com esse nome") from e
        self.con.commit()
        return {"id": cur.lastrowid, "nome": nome, "meta": meta}

    def listar_categorias(self) -> list[dict]:
        return [dict(r) for r in self.con.execute("SELECT id, nome, meta FROM categorias ORDER BY nome")]

    def remover_categoria(self, categoria_id: int, forcar: bool = False) -> None:
        """Remove a categoria. Se ela tem despesas, só remove com forcar=True (apaga as despesas junto)."""
        com_despesas = self.con.execute(
            "SELECT COUNT(*) FROM despesas WHERE categoria_id = ?", (categoria_id,)
        ).fetchone()[0]
        existe = self.con.execute("SELECT 1 FROM categorias WHERE id = ?", (categoria_id,)).fetchone()
        if not existe:
            raise LookupError("categoria não encontrada")
        if com_despesas and not forcar:
            raise Conflito(f"a categoria tem {com_despesas} despesa(s); confirme para apagar junto")
        self.con.execute("DELETE FROM categorias WHERE id = ?", (categoria_id,))
        self.con.commit()

    def atualizar_despesa(self, despesa_id: int, categoria_id: int, descricao: str, valor: float, data: str) -> dict:
        descricao = _validar_despesa(descricao, valor, data)
        if not self.con.execute("SELECT 1 FROM despesas WHERE id = ?", (despesa_id,)).fetchone():
            raise LookupError("despesa não encontrada")
        if not self.con.execute("SELECT 1 FROM categorias WHERE id = ?", (categoria_id,)).fetchone():
            raise LookupError("categoria não encontrada")
        self.con.execute(
            "UPDATE despesas SET categoria_id = ?, descricao = ?, valor = ?, data = ? WHERE id = ?",
            (categoria_id, descricao, valor, data, despesa_id),
        )
        self.con.commit()
        return {"id": despesa_id, "categoria_id": categoria_id, "descricao": descricao, "valor": valor, "data": data}

    def remover_despesa(self, despesa_id: int) -> None:
        cur = self.con.execute("DELETE FROM despesas WHERE id = ?", (despesa_id,))
        self.con.commit()
        if cur.rowcount == 0:
            raise LookupError("despesa não encontrada")

    def exportar_csv(self, mes: str) -> str:
        """Despesas do mês em CSV (cabeçalho e separador ponto e vírgula, para abrir direto no Excel do Brasil)."""
        linhas = ["data;categoria;descricao;valor"]
        for d in self.despesas_do_mes(mes):
            descricao = d["descricao"].replace('"', '""')
            valor = f'{d["valor"]:.2f}'.replace(".", ",")
            linhas.append(f'{d["data"]};{d["categoria"]};"{descricao}";{valor}')
        return "\n".join(linhas) + "\n"

    def historico(self, meses: int = 6, ate: str = None) -> list[dict]:
        """Total gasto por mês nos últimos `meses` meses até `ate` (AAAA-MM), do mais antigo ao mais recente."""
        if not 1 <= meses <= 36:
            raise ValidationError("meses deve estar entre 1 e 36")
        fim = ate or dt.date.today().strftime("%Y-%m")
        if not re.fullmatch(r"\d{4}-\d{2}", fim):
            raise ValidationError("mês deve estar no formato AAAA-MM")
        ano, mes = int(fim[:4]), int(fim[5:])
        lista = []
        for _ in range(meses):
            lista.append(f"{ano:04d}-{mes:02d}")
            mes -= 1
            if mes == 0:
                mes, ano = 12, ano - 1
        lista.reverse()
        out = []
        for m in lista:
            total = self.con.execute(
                "SELECT COALESCE(SUM(valor), 0) FROM despesas WHERE substr(data, 1, 7) = ?", (m,)
            ).fetchone()[0]
            out.append({"mes": m, "total": round(total, 2)})
        return out

    def registrar_despesa(self, categoria_id: int, descricao: str, valor: float, data: str) -> dict:
        descricao = _validar_despesa(descricao, valor, data)
        existe = self.con.execute("SELECT 1 FROM categorias WHERE id = ?", (categoria_id,)).fetchone()
        if not existe:
            raise LookupError("categoria não encontrada")
        cur = self.con.execute(
            "INSERT INTO despesas (categoria_id, descricao, valor, data) VALUES (?, ?, ?, ?)",
            (categoria_id, descricao, valor, data),
        )
        self.con.commit()
        return {"id": cur.lastrowid, "categoria_id": categoria_id, "descricao": descricao,
                "valor": valor, "data": data}

    def despesas_do_mes(self, mes: str) -> list[dict]:
        if not re.fullmatch(r"\d{4}-\d{2}", mes or ""):
            raise ValidationError("mês deve estar no formato AAAA-MM")
        rows = self.con.execute(
            """SELECT d.id, d.descricao, d.valor, d.data, c.nome AS categoria
               FROM despesas d JOIN categorias c ON c.id = d.categoria_id
               WHERE substr(d.data, 1, 7) = ? ORDER BY d.data DESC, d.id DESC""",
            (mes,),
        )
        return [dict(r) for r in rows]

    def resumo(self, mes: str) -> dict:
        """Total gasto por categoria no mês comparado à meta."""
        if not re.fullmatch(r"\d{4}-\d{2}", mes or ""):
            raise ValidationError("mês deve estar no formato AAAA-MM")
        rows = self.con.execute(
            """SELECT c.id, c.nome, c.meta, COALESCE(SUM(d.valor), 0) AS gasto
               FROM categorias c
               LEFT JOIN despesas d ON d.categoria_id = c.id AND substr(d.data, 1, 7) = ?
               GROUP BY c.id ORDER BY c.nome""",
            (mes,),
        )
        itens = []
        for r in rows:
            gasto = round(r["gasto"], 2)
            itens.append({
                "categoria": r["nome"], "meta": r["meta"], "gasto": gasto,
                "saldo": round(r["meta"] - gasto, 2),
                "estourou": r["meta"] > 0 and gasto > r["meta"],
            })
        return {"mes": mes, "total": round(sum(i["gasto"] for i in itens), 2), "categorias": itens}
