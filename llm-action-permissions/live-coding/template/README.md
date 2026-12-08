# Шаблон «Права и безопасность действий»

Стартовая точка вебинара: обвязка контура готова, четыре функции прав
подняты как TODO. Эталон — `../example/`.

## Запуск

```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
cp .env.example .env            # LLM: LM Studio или облако

# терминал 1 — контур (issuer + 3 MCP + guardrail), порт 9000
.venv/bin/python contour.py

# терминал 2 — проверки без LLM: зелёнеют по мере заполнения TODO
.venv/bin/python smoke.py

# терминал 2 — живой диалог / сценарии (после TODO 1–2)
.venv/bin/python -m agent.cli --user anna
.venv/bin/python -m agent.cli --script all
```

До заполнения TODO контур отвечает 401 на любой вызов MCP (проверка
токена не написана — сервер никого не пускает), а CLI честно сообщает,
какой TODO не хватает.

## Что пишем на вебинаре

| TODO | Файл | Функция | Раздел |
|---|---|---|---|
| 1 | `agent/permissions.py` | `allowlist_from_claims` — роль × scope → набор операций сессии | §2 |
| 2 | `server_auth.py` | `verify_bearer` — подпись по JWKS, iss, aud, exp на MCP-сервере | §6 |
| 3 | `agent/permissions.py` | `visible_tools` — барьер 1: фильтрация набора до LLM | §5 |
| 4 | `agent/permissions.py` | `admit` — барьер 2: субъект × операция × объект до вызова | §5 |

Готово в шаблоне (разбираем, не пишем): издатель токенов и JWKS
(`issuer.py`), кэш ключей и сборка MCPServer с авторизацией
(`server_auth.py`), три MCP-сервера с субъектом из claims (`servers/`),
guardrail-сервис (`guardrail.py`), токены на сессию с перевыпуском
(`agent/tokens.py`), обёртки инструментов и соединения (`agent/mcpclient.py`),
ход диалога с подтверждением, исполнением, аудитом, лимитами, бюджетом
и эскалацией (`agent/orchestration.py`).

## Пользователи стенда

| Логин | Роль | scope | Что может |
|---|---|---|---|
| anna | client | tariffs:read **tariffs:write** | чтение + подготовка смены тарифа (≤2 за сессию) |
| boris | client | tariffs:read | только чтение: scope без tariffs:write |
| olga | operator | tariffs:read support:read | чтение своих и чужих данных; действий нет |

## Команды REPL

`/audit` журнал · `/tickets` тикеты оператору · `/reset` сброс стенда ·
`/expire-token` истечь токены (демо авто-refresh) · `/guardrail-down|up` ·
`/billing-quota N` остаток дневного лимита сервера · `/budget-set N` ·
`/operator` эскалация руками · `/quit`.

## Самопроверка

- `smoke.py` — 9 групп проверок по разделам вебинара; полностью зелёный
  только когда все TODO заполнены.
- `python -m agent.cli --script all` — 10 сценариев с LLM: happy path,
  инъекция в чате, IDOR, indirect injection из базы знаний, оператор,
  лимиты сессии, истечение токена, отказ guardrail, дневной лимит
  биллинга, бюджет диалога.
- Сверка с эталоном: `diff -r . ../example` (кроме `.venv`, `audit.jsonl`,
  `tickets.jsonl`, README).
