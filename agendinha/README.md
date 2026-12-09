# agendinha

Agenda de atendimento para pequenos negócios (salão, oficina, consultório). O cliente escolhe o serviço e o dia, vê os horários livres e agenda. Recebe um código para cancelar. O administrador vê a agenda do dia e cancela o que for preciso.

Feito com Node.js e o módulo `node:sqlite` embutido, **sem dependências externas**.

## Como rodar

Requer Node 22.5 ou superior.

```sh
AGENDA_ADMIN_TOKEN="$(openssl rand -hex 24)" npm start
# http://127.0.0.1:8000  (PORT muda a porta; AGENDA_BANCO muda o arquivo do banco)
npm test
```

Sem `AGENDA_ADMIN_TOKEN`, o programa gera um token para aquela execução e mostra no terminal.

## Configuração

| Variável | Padrão | Descrição |
|---|---|---|
| `AGENDA_ADMIN_TOKEN` | gerado a cada execução | Token do administrador |
| `AGENDA_INICIO` | `09:00` | Início do expediente |
| `AGENDA_FIM` | `18:00` | Fim do expediente |
| `AGENDA_FOLGAS` | `0` | Dias fechados, de 0 (domingo) a 6 (sábado), separados por vírgula |
| `AGENDA_BANCO` | `agendinha.db` | Arquivo SQLite |
| `PORT` | `8000` | Porta |

## Regras

- Horários de 30 em 30 minutos, dentro do expediente.
- Um horário não pode colidir com outro agendamento ativo.
- **Não agenda no passado**, e no dia de hoje não oferece horários que já começaram.
- Dias de folga aparecem sem horários livres.
- Ao agendar, a API devolve um **código de cancelamento**. Quem tem o código cancela o próprio agendamento.
- Cancelamento é lógico (`cancelado = 1`), para manter o histórico.

## Quem pode o quê

| Ação | Quem |
|---|---|
| Ver serviços e horários livres | Qualquer um |
| Agendar | Qualquer um |
| Cancelar | Quem tem o código do agendamento, ou o administrador |
| Criar serviço | Administrador |
| Ver a agenda do dia | Administrador |

## API

| Método | Rota | Descrição |
|---|---|---|
| GET | `/api/servicos` | Lista serviços |
| POST | `/api/servicos` | `{"nome", "duracao"}`. Admin |
| GET | `/api/horarios?servico=1&data=AAAA-MM-DD` | Horários livres |
| GET | `/api/agendamentos?data=AAAA-MM-DD` | Agenda do dia. Admin |
| POST | `/api/agendamentos` | `{"servico_id", "data", "hora", "cliente", "telefone"}`. Devolve `codigo` |
| POST | `/api/agendamentos/{id}/cancelar` | Corpo `{"codigo"}`, ou header `Authorization: Bearer <token>` |
| GET | `/healthz` | Verificação de saúde |

Admin usa `Authorization: Bearer <AGENDA_ADMIN_TOKEN>`.

## Limitações

- Sem envio de mensagens (lembrete por WhatsApp, por exemplo). Seria o próximo passo.
- Um único administrador, com um token. Não há contas de usuário.
- Pense antes de expor na internet: use HTTPS num proxy na frente.

## Desenvolvimento

```sh
npm test
```

## Licença

MIT. Veja [LICENSE](LICENSE).
