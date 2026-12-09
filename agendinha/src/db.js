import { DatabaseSync } from "node:sqlite";

export function abrirBanco(caminho = ":memory:") {
  const db = new DatabaseSync(caminho);
  db.exec("PRAGMA foreign_keys = ON; PRAGMA busy_timeout = 5000");
  db.exec(`
    CREATE TABLE IF NOT EXISTS servicos (
      id INTEGER PRIMARY KEY,
      nome TEXT NOT NULL UNIQUE,
      duracao INTEGER NOT NULL CHECK (duracao > 0)
    );
    CREATE TABLE IF NOT EXISTS agendamentos (
      id INTEGER PRIMARY KEY,
      servico_id INTEGER NOT NULL REFERENCES servicos(id),
      data TEXT NOT NULL,
      inicio INTEGER NOT NULL,
      fim INTEGER NOT NULL,
      cliente TEXT NOT NULL,
      telefone TEXT NOT NULL,
      codigo TEXT NOT NULL DEFAULT '',
      cancelado INTEGER NOT NULL DEFAULT 0,
      CHECK (fim > inicio)
    );
    CREATE INDEX IF NOT EXISTS idx_agenda_data ON agendamentos (data, cancelado);
  `);
  // Migração: bancos criados antes do código de cancelamento ganham a coluna.
  const colunas = db.prepare("PRAGMA table_info(agendamentos)").all().map((c) => c.name);
  if (!colunas.includes("codigo")) {
    db.exec("ALTER TABLE agendamentos ADD COLUMN codigo TEXT NOT NULL DEFAULT ''");
  }
  return db;
}
