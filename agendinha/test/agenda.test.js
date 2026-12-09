import { test } from "node:test";
import assert from "node:assert/strict";
import { Agenda, horariosLivres, paraMinutos, ErroValidacao, ErroNaoEncontrado, ErroPermissao, expedienteDoAmbiente } from "../src/agenda.js";
import { abrirBanco } from "../src/db.js";
import { criarServidor } from "../src/server.js";

// Relógio fixo: 20/05/2026 às 08:00 (horário local). Todas as datas dos testes são futuras, salvo quando dito.
const relogio = () => new Date(2026, 4, 20, 8, 0);
const novaAgenda = (opcoes = {}) => new Agenda(abrirBanco(":memory:"), { agora: relogio, ...opcoes });

test("horariosLivres pula blocos ocupados", () => {
  const livres = horariosLivres({ inicio: 540, fim: 600 }, [{ inicio: 540, fim: 570 }], 30, 30);
  assert.deepEqual(livres, [570]);
});

test("horariosLivres pula o que já começou", () => {
  // Expediente 09:00-10:00, agora 09:15, serviço de 30 min: só 09:30 ainda cabe.
  const livres = horariosLivres({ inicio: 540, fim: 600 }, [], 30, 30, 555);
  assert.deepEqual(livres, [570]);
});

test("agendar bloqueia conflito e fora do expediente", () => {
  const a = novaAgenda();
  const s = a.criarServico("Corte", 60);
  a.agendar({ servicoId: s.id, data: "2026-06-01", hora: "10:00", cliente: "Ana", telefone: "92 99999-1111" });
  assert.throws(() => a.agendar({ servicoId: s.id, data: "2026-06-01", hora: "10:30", cliente: "Bia", telefone: "92 98888-2222" }), ErroValidacao);
  assert.throws(() => a.agendar({ servicoId: s.id, data: "2026-06-01", hora: "17:30", cliente: "Bia", telefone: "92 98888-2222" }), ErroValidacao);
  const livres = a.horariosDisponiveis(s.id, "2026-06-01");
  assert.ok(!livres.includes("10:00") && !livres.includes("10:30"));
});

test("agendar devolve um código de cancelamento", () => {
  const a = novaAgenda();
  const s = a.criarServico("Corte", 30);
  const ag = a.agendar({ servicoId: s.id, data: "2026-06-01", hora: "10:00", cliente: "Ana", telefone: "92 99999-1111" });
  assert.match(ag.codigo, /^[0-9a-f]{8}$/);
});

test("cancelar exige o código, a menos que seja administrador", () => {
  const a = novaAgenda();
  const s = a.criarServico("Corte", 30);
  const ag = a.agendar({ servicoId: s.id, data: "2026-06-01", hora: "10:00", cliente: "Ana", telefone: "92 99999-1111" });
  assert.throws(() => a.cancelar(ag.id), ErroPermissao);
  assert.throws(() => a.cancelar(ag.id, { codigo: "errado" }), ErroPermissao);
  a.cancelar(ag.id, { codigo: ag.codigo });
  assert.throws(() => a.cancelar(ag.id, { codigo: ag.codigo }), ErroNaoEncontrado);

  const outro = a.agendar({ servicoId: s.id, data: "2026-06-01", hora: "11:00", cliente: "Bia", telefone: "92 98888-2222" });
  a.cancelar(outro.id, { admin: true });
  assert.equal(a.agendamentosDoDia("2026-06-01").length, 0);
});

test("cancelar libera o horário", () => {
  const a = novaAgenda();
  const s = a.criarServico("Corte", 60);
  const ag = a.agendar({ servicoId: s.id, data: "2026-06-01", hora: "10:00", cliente: "Ana", telefone: "92 99999-1111" });
  a.cancelar(ag.id, { codigo: ag.codigo });
  assert.ok(a.horariosDisponiveis(s.id, "2026-06-01").includes("10:00"));
});

test("não agenda no passado", () => {
  const a = novaAgenda();
  const s = a.criarServico("Corte", 30);
  assert.throws(() => a.agendar({ servicoId: s.id, data: "2026-05-19", hora: "10:00", cliente: "Ana", telefone: "92 99999-1111" }), ErroValidacao);
  assert.deepEqual(a.horariosDisponiveis(s.id, "2026-05-19"), []);
});

test("hoje, só mostra horários que ainda não começaram", () => {
  // Relógio em 09:15: 09:00 já passou; 09:30 ainda vale.
  const a = new Agenda(abrirBanco(":memory:"), { agora: () => new Date(2026, 4, 20, 9, 15) });
  const s = a.criarServico("Corte", 30);
  const hoje = a.horariosDisponiveis(s.id, "2026-05-20");
  assert.ok(!hoje.includes("09:00"));
  assert.ok(hoje.includes("09:30"));
  assert.throws(() => a.agendar({ servicoId: s.id, data: "2026-05-20", hora: "09:00", cliente: "Ana", telefone: "92 99999-1111" }), /passou/);
});

test("dias de folga ficam fechados", () => {
  // 2026-06-07 é domingo.
  const a = novaAgenda({ folgas: [0] });
  const s = a.criarServico("Corte", 30);
  assert.deepEqual(a.horariosDisponiveis(s.id, "2026-06-07"), []);
  assert.throws(() => a.agendar({ servicoId: s.id, data: "2026-06-07", hora: "10:00", cliente: "Ana", telefone: "92 99999-1111" }), /fechado/);
});

test("validações de dados", () => {
  const a = novaAgenda();
  assert.throws(() => paraMinutos("25:00"), ErroValidacao);
  assert.throws(() => a.horariosDisponiveis(1, "2026-02-30"), ErroValidacao);
  assert.throws(() => a.criarServico("", 30), ErroValidacao);
  assert.throws(() => a.criarServico("X", 0), ErroValidacao);
});

test("expediente e folgas vêm do ambiente, com validação", () => {
  const cfg = expedienteDoAmbiente({ AGENDA_INICIO: "08:30", AGENDA_FIM: "17:00", AGENDA_FOLGAS: "0,6" });
  assert.deepEqual(cfg.expediente, { inicio: 510, fim: 1020 });
  assert.deepEqual(cfg.folgas, [0, 6]);
  assert.throws(() => expedienteDoAmbiente({ AGENDA_FOLGAS: "9" }), ErroValidacao);
  assert.throws(() => expedienteDoAmbiente({ AGENDA_INICIO: "nove" }), ErroValidacao);
});

async function comServidor(opcoes, fn) {
  const agenda = novaAgenda();
  const srv = criarServidor(agenda, opcoes);
  await new Promise((r) => srv.listen(0, "127.0.0.1", r));
  const base = `http://127.0.0.1:${srv.address().port}`;
  try {
    await fn(base, agenda);
  } finally {
    await new Promise((r) => srv.close(r));
  }
}

test("API: criar serviço exige token de administrador", async () => {
  await comServidor({ adminToken: "segredo-de-teste" }, async (base) => {
    const semToken = await fetch(`${base}/api/servicos`, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ nome: "Corte", duracao: 30 }) });
    assert.equal(semToken.status, 403);
    const comToken = await fetch(`${base}/api/servicos`, { method: "POST", headers: { "Content-Type": "application/json", Authorization: "Bearer segredo-de-teste" }, body: JSON.stringify({ nome: "Corte", duracao: 30 }) });
    assert.equal(comToken.status, 201);
  });
});

test("API: cancelar com código do cliente e healthz", async () => {
  await comServidor({ adminToken: "segredo-de-teste" }, async (base, agenda) => {
    const s = agenda.criarServico("Corte", 30);
    const criado = await fetch(`${base}/api/agendamentos`, { method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ servico_id: s.id, data: "2026-06-01", hora: "10:00", cliente: "Ana", telefone: "92 99999-1111" }) });
    const ag = await criado.json();
    const errado = await fetch(`${base}/api/agendamentos/${ag.id}/cancelar`, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ codigo: "x" }) });
    assert.equal(errado.status, 403);
    const certo = await fetch(`${base}/api/agendamentos/${ag.id}/cancelar`, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ codigo: ag.codigo }) });
    assert.equal(certo.status, 200);
    const saude = await fetch(`${base}/healthz`);
    assert.equal(saude.status, 200);
  });
});

test("API: agenda do dia é restrita ao administrador", async () => {
  await comServidor({ adminToken: "segredo-de-teste" }, async (base) => {
    const r = await fetch(`${base}/api/agendamentos?data=2026-06-01`);
    assert.equal(r.status, 403);
  });
});
