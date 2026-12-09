import http from "node:http";
import { readFile } from "node:fs/promises";
import { fileURLToPath } from "node:url";
import path from "node:path";
import { randomBytes, timingSafeEqual } from "node:crypto";
import { Agenda, ErroValidacao, ErroNaoEncontrado, ErroPermissao, expedienteDoAmbiente } from "./agenda.js";
import { abrirBanco } from "./db.js";

const PUBLIC = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..", "public");
const TIPOS = { ".html": "text/html; charset=utf-8", ".js": "text/javascript; charset=utf-8" };

/**
 * @param {Agenda} agenda
 * @param {{adminToken?: string}} [opcoes]  token de administrador (criar serviços, cancelar pela agenda)
 */
export function criarServidor(agenda, { adminToken = "" } = {}) {
  const ehAdmin = (req) => {
    const esperado = Buffer.from(`Bearer ${adminToken}`);
    const recebido = Buffer.from(req.headers.authorization ?? "");
    return adminToken !== "" && recebido.length === esperado.length && timingSafeEqual(recebido, esperado);
  };

  return http.createServer(async (req, res) => {
    const url = new URL(req.url, "http://localhost");
    const enviar = (status, corpo, tipo = "application/json; charset=utf-8") => {
      res.writeHead(status, { "Content-Type": tipo });
      res.end(typeof corpo === "string" || Buffer.isBuffer(corpo) ? corpo : JSON.stringify(corpo));
    };
    const erro = (status, msg) => enviar(status, { erro: msg });
    const exigeAdmin = () => {
      if (!ehAdmin(req)) throw new ErroPermissao("token de administrador inválido");
    };
    try {
      if (req.method === "GET" && url.pathname === "/healthz") return enviar(200, { status: "ok" });
      if (req.method === "GET" && url.pathname === "/api/servicos") return enviar(200, agenda.listarServicos());
      if (req.method === "POST" && url.pathname === "/api/servicos") {
        exigeAdmin();
        const c = await corpo(req);
        return enviar(201, agenda.criarServico(c.nome, c.duracao));
      }
      if (req.method === "GET" && url.pathname === "/api/horarios") {
        return enviar(200, agenda.horariosDisponiveis(Number(url.searchParams.get("servico")), url.searchParams.get("data")));
      }
      if (req.method === "GET" && url.pathname === "/api/agendamentos") {
        exigeAdmin();
        return enviar(200, agenda.agendamentosDoDia(url.searchParams.get("data")));
      }
      if (req.method === "POST" && url.pathname === "/api/agendamentos") {
        const c = await corpo(req);
        return enviar(201, agenda.agendar({ servicoId: Number(c.servico_id), data: c.data, hora: c.hora,
          cliente: c.cliente, telefone: c.telefone }));
      }
      const cancel = /^\/api\/agendamentos\/(\d+)\/cancelar$/.exec(url.pathname);
      if (req.method === "POST" && cancel) {
        const c = await corpo(req);
        agenda.cancelar(Number(cancel[1]), { codigo: c.codigo, admin: ehAdmin(req) });
        return enviar(200, { ok: true });
      }
      if (req.method === "GET" && url.pathname.startsWith("/api/")) return erro(404, "rota não encontrada");
      if (req.method === "GET") return arquivo(url.pathname, enviar);
      return erro(405, "método não permitido");
    } catch (e) {
      if (e instanceof ErroValidacao) return erro(400, e.message);
      if (e instanceof ErroNaoEncontrado) return erro(404, e.message);
      if (e instanceof ErroPermissao) return erro(403, e.message);
      if (e instanceof SyntaxError) return erro(400, "JSON inválido");
      console.error(e);
      return erro(500, "erro interno");
    }
  });
}

async function corpo(req) {
  let dados = "";
  for await (const parte of req) {
    dados += parte;
    if (dados.length > 65536) throw new ErroValidacao("corpo grande demais");
  }
  return dados ? JSON.parse(dados) : {};
}

async function arquivo(pathname, enviar) {
  const rel = pathname === "/" ? "index.html" : pathname.slice(1);
  const alvo = path.resolve(PUBLIC, rel);
  if (!alvo.startsWith(PUBLIC + path.sep)) return enviar(404, { erro: "não encontrado" });
  try {
    const dados = await readFile(alvo);
    return enviar(200, dados, TIPOS[path.extname(alvo)] ?? "application/octet-stream");
  } catch {
    return enviar(404, { erro: "não encontrado" });
  }
}

if (process.argv[1] === fileURLToPath(import.meta.url)) {
  const porta = Number(process.env.PORT ?? 8000);
  const { expediente, folgas } = expedienteDoAmbiente();
  // Sem token configurado, gera um para esta execução e mostra no terminal.
  const adminToken = process.env.AGENDA_ADMIN_TOKEN || randomBytes(16).toString("hex");
  const agenda = new Agenda(abrirBanco(process.env.AGENDA_BANCO ?? "agendinha.db"), { expediente, folgas });
  criarServidor(agenda, { adminToken }).listen(porta, "127.0.0.1", () => {
    console.log(`agendinha em http://127.0.0.1:${porta}`);
    if (!process.env.AGENDA_ADMIN_TOKEN) console.log(`token de administrador desta execução: ${adminToken}`);
  });
}
