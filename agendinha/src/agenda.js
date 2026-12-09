// Regras da agenda: serviços, horários livres e agendamentos sem conflito.
// Horários em minutos desde 00:00 do dia; datas no formato AAAA-MM-DD.

import { randomBytes } from "node:crypto";

export class ErroValidacao extends Error {}
export class ErroNaoEncontrado extends Error {}
export class ErroPermissao extends Error {}

const DATA_RE = /^\d{4}-\d{2}-\d{2}$/;
const HORA_RE = /^([01]\d|2[0-3]):([0-5]\d)$/;

export function paraMinutos(hora) {
  const m = HORA_RE.exec(hora ?? "");
  if (!m) throw new ErroValidacao("horário deve estar no formato HH:MM");
  return Number(m[1]) * 60 + Number(m[2]);
}

export function paraHora(min) {
  return `${String(Math.floor(min / 60)).padStart(2, "0")}:${String(min % 60).padStart(2, "0")}`;
}

export function validarData(data) {
  const valida = DATA_RE.test(data ?? "") && !Number.isNaN(Date.parse(data + "T00:00:00Z"))
    && new Date(data + "T00:00:00Z").toISOString().startsWith(data);
  if (!valida) throw new ErroValidacao("data deve estar no formato AAAA-MM-DD");
  return data;
}

/** Data local de um instante, no formato AAAA-MM-DD. */
export function dataLocal(instante) {
  const p = (n) => String(n).padStart(2, "0");
  return `${instante.getFullYear()}-${p(instante.getMonth() + 1)}-${p(instante.getDate())}`;
}

/** Dia da semana de uma data AAAA-MM-DD: 0 = domingo. */
export function diaDaSemana(data) {
  return new Date(data + "T12:00:00").getDay();
}

/**
 * Calcula os horários de início livres em um dia.
 * @param {{inicio:number, fim:number}} expediente  janela de trabalho em minutos
 * @param {Array<{inicio:number, fim:number}>} ocupados  agendamentos do dia
 * @param {number} duracao  duração do serviço em minutos
 * @param {number} passo  intervalo entre opções, em minutos
 * @param {number} [agoraMin]  se informado, pula horários que já começaram
 */
export function horariosLivres(expediente, ocupados, duracao, passo = 30, agoraMin = -Infinity) {
  const livres = [];
  for (let t = expediente.inicio; t + duracao <= expediente.fim; t += passo) {
    if (t <= agoraMin) continue;
    const fimNovo = t + duracao;
    const conflita = ocupados.some((o) => t < o.fim && o.inicio < fimNovo);
    if (!conflita) livres.push(t);
  }
  return livres;
}

/** Lê o expediente de variáveis de ambiente (AGENDA_INICIO, AGENDA_FIM, AGENDA_FOLGAS). */
export function expedienteDoAmbiente(env = process.env) {
  const min = (v, padrao) => {
    if (!v) return padrao;
    const m = HORA_RE.exec(v);
    if (!m) throw new ErroValidacao(`horário inválido na configuração: ${v}`);
    return Number(m[1]) * 60 + Number(m[2]);
  };
  const folgas = (env.AGENDA_FOLGAS ?? "0")
    .split(",").map((d) => d.trim()).filter(Boolean).map(Number);
  if (folgas.some((d) => !Number.isInteger(d) || d < 0 || d > 6)) {
    throw new ErroValidacao("AGENDA_FOLGAS deve ter dias de 0 (domingo) a 6 (sábado)");
  }
  return {
    expediente: { inicio: min(env.AGENDA_INICIO, 9 * 60), fim: min(env.AGENDA_FIM, 18 * 60) },
    folgas,
  };
}

export class Agenda {
  /**
   * @param {object} db  banco (node:sqlite)
   * @param {object} opcoes
   * @param {{inicio:number, fim:number}} [opcoes.expediente]
   * @param {number} [opcoes.passo]
   * @param {number[]} [opcoes.folgas]  dias da semana fechados (0 = domingo)
   * @param {() => Date} [opcoes.agora]  relógio, injetável para testes
   */
  constructor(db, { expediente = { inicio: 9 * 60, fim: 18 * 60 }, passo = 30, folgas = [], agora = () => new Date() } = {}) {
    this.db = db;
    this.expediente = expediente;
    this.passo = passo;
    this.folgas = folgas;
    this.agora = agora;
  }

  criarServico(nome, duracaoMin) {
    nome = (nome ?? "").trim();
    if (!nome) throw new ErroValidacao("nome do serviço é obrigatório");
    const dur = Number(duracaoMin);
    if (!Number.isInteger(dur) || dur <= 0 || dur > 480) throw new ErroValidacao("duração entre 1 e 480 minutos");
    const r = this.db.prepare("INSERT INTO servicos (nome, duracao) VALUES (?, ?)").run(nome, dur);
    return { id: Number(r.lastInsertRowid), nome, duracao: dur };
  }

  listarServicos() {
    return this.db.prepare("SELECT id, nome, duracao FROM servicos ORDER BY nome").all();
  }

  /** Situação de uma data em relação a agora: "passada", "hoje" ou "futura". */
  situacao(data) {
    const hoje = dataLocal(this.agora());
    if (data < hoje) return "passada";
    return data === hoje ? "hoje" : "futura";
  }

  /** Minutos desde 00:00 agora, se a data for hoje; senão -Infinity (nada a pular). */
  minutosAgoraSe(data) {
    if (this.situacao(data) !== "hoje") return -Infinity;
    const d = this.agora();
    return d.getHours() * 60 + d.getMinutes();
  }

  horariosDisponiveis(servicoId, data) {
    validarData(data);
    if (this.situacao(data) === "passada") return [];
    if (this.folgas.includes(diaDaSemana(data))) return [];
    const servico = this.db.prepare("SELECT duracao FROM servicos WHERE id = ?").get(servicoId);
    if (!servico) throw new ErroNaoEncontrado("serviço não encontrado");
    const ocupados = this.db
      .prepare("SELECT inicio, fim FROM agendamentos WHERE data = ? AND cancelado = 0")
      .all(data);
    return horariosLivres(this.expediente, ocupados, servico.duracao, this.passo, this.minutosAgoraSe(data))
      .map(paraHora);
  }

  /** Cria um agendamento. Devolve também um código, que o cliente usa para cancelar. */
  agendar({ servicoId, data, hora, cliente, telefone }) {
    validarData(data);
    cliente = (cliente ?? "").trim();
    telefone = (telefone ?? "").trim();
    if (!cliente) throw new ErroValidacao("nome do cliente é obrigatório");
    if (!/^[0-9 ()+-]{8,20}$/.test(telefone)) throw new ErroValidacao("telefone inválido");
    if (this.situacao(data) === "passada") throw new ErroValidacao("não é possível agendar no passado");
    if (this.folgas.includes(diaDaSemana(data))) throw new ErroValidacao("fechado neste dia");

    const servico = this.db.prepare("SELECT duracao FROM servicos WHERE id = ?").get(servicoId);
    if (!servico) throw new ErroNaoEncontrado("serviço não encontrado");

    const inicio = paraMinutos(hora);
    const fim = inicio + servico.duracao;
    if (inicio < this.expediente.inicio || fim > this.expediente.fim) {
      throw new ErroValidacao("fora do expediente");
    }
    if (inicio <= this.minutosAgoraSe(data)) throw new ErroValidacao("esse horário já passou");
    const conflito = this.db
      .prepare("SELECT 1 FROM agendamentos WHERE data = ? AND cancelado = 0 AND inicio < ? AND ? < fim")
      .get(data, fim, inicio);
    if (conflito) throw new ErroValidacao("horário já ocupado");

    const codigo = randomBytes(4).toString("hex");
    const r = this.db
      .prepare("INSERT INTO agendamentos (servico_id, data, inicio, fim, cliente, telefone, codigo) VALUES (?, ?, ?, ?, ?, ?, ?)")
      .run(servicoId, data, inicio, fim, cliente, telefone, codigo);
    return { id: Number(r.lastInsertRowid), data, hora: paraHora(inicio), fim: paraHora(fim), cliente, codigo };
  }

  agendamentosDoDia(data) {
    validarData(data);
    return this.db.prepare(`
      SELECT a.id, a.data, a.cliente, a.telefone, s.nome AS servico,
             a.inicio, a.fim
      FROM agendamentos a JOIN servicos s ON s.id = a.servico_id
      WHERE a.data = ? AND a.cancelado = 0
      ORDER BY a.inicio`).all(data)
      .map((a) => ({ ...a, hora: paraHora(a.inicio), fim: paraHora(a.fim) }));
  }

  /**
   * Cancela um agendamento. Quem tem o código do agendamento cancela; quem é administrador
   * cancela sem código (passe admin: true depois de checar o token).
   */
  cancelar(id, { codigo, admin = false } = {}) {
    const atual = this.db.prepare("SELECT codigo FROM agendamentos WHERE id = ? AND cancelado = 0").get(id);
    if (!atual) throw new ErroNaoEncontrado("agendamento não encontrado ou já cancelado");
    if (!admin && (!codigo || codigo !== atual.codigo)) {
      throw new ErroPermissao("código de cancelamento inválido");
    }
    this.db.prepare("UPDATE agendamentos SET cancelado = 1 WHERE id = ?").run(id);
  }
}
