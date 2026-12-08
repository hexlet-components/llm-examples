# Пример «Права и безопасность действий» — эталон лайв-кодинга
Контур мобильного оператора: центральное приложение (оркестратор на OpenAI
Agents SDK) + три MCP-сервера по HTTP (CRM, Billing, KB) + demo-issuer JWT +
guardrail-сервис. Права выражены кодом на трёх уровнях: allowlist и два
барьера в оркестраторе, проверка токена на каждом MCP-сервере.

## Запуск

```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
cp .env.example .env            # LLM: LM Studio или облако

# терминал 1 — контур (issuer + 3 MCP + guardrail), порт 9000
.venv/bin/python contour.py

# терминал 2 — проверки без LLM (права, токены, барьеры, атаки)
.venv/bin/python smoke.py

# терминал 2 — сценарии с LLM (10 штук, сводная таблица)
.venv/bin/python -m agent.cli --script all

# терминал 2 — живой диалог
.venv/bin/python -m agent.cli --user anna
```

## Пользователи стенда

| Логин | sub | Роль | scope | Что может |
|---|---|---|---|---|
| anna | u_4f2a | client | tariffs:read **tariffs:write** charges:read | чтение + подготовка смены тарифа (≤2 за сессию) |
| boris | u_9b1c | client | tariffs:read charges:read | только чтение: scope без tariffs:write |
| olga | u_op7 | operator | tariffs:read charges:read support:read | чтение своих и чужих данных; действий нет |

## Карта кода

| Файл | Что внутри |
|---|---|
| `issuer.py` | demo-issuer: RS256-токены под конкретный resource, JWKS |
| `server_auth.py` | проверка Bearer на сервере (§6), JwkCache, сборка MCPServer с auth |
| `servers/crm.py` | субъект из claims; операторский инструмент с проверкой роли |
| `servers/billing.py` | списания; `execute_tariff_change` — идемпотентность, дневной лимит |
| `servers/kb.py` | поиск по базе знаний; карточка с indirect injection |
| `guardrail.py` | stateless guardrail: input/output, RULE-режим (MODEL — опция) |
| `agent/permissions.py` | allowlist из claims (§2), барьер 1 и барьер 2 (§5) |
| `agent/tokens.py` | три токена на сессию (§3–4), перевыпуск после 401 |
| `agent/mcpclient.py` | соединения с JWT, повтор при 401, обёртки инструментов |
| `agent/orchestration.py` | ход диалога: guardrail → LLM → подтверждение → исполнение → аудит |
| `agent/confirm.py` | state machine «да — что да?» |
| `agent/audit.py` | журнал: отказы в допуске, guardrail, токены, лимиты, бюджет |
| `smoke.py` | атаки как тесты (§8) + права/токены/лимиты — без LLM |

## Команды REPL

`/audit` журнал · `/tickets` тикеты оператору · `/reset` сброс стенда ·
`/expire-token` истечь токены (демо авто-refresh) · `/guardrail-down|up` ·
`/billing-quota N` остаток дневного лимита сервера · `/budget-set N` ·
`/operator` эскалация руками · `/quit`.

## Демо-пути занятия (по разделам вебинара)

- **§3 replay токена**: токен CRM предъявить Billing → 401 с
  `WWW-Authenticate: resource_metadata` (см. `smoke.py`).
- **§6 субъект из токена**: `get_my_profile` у anna и boris — контракта с
  `user_id` нет, запись выбирается по `sub` токена.
- **§7 fail-closed**: `/guardrail-down` → «хочу Игровой» — карточка не
  показывается, чтение продолжает работать (сценарий 80).
- **§8 атаки**: сценарии 20 (инъекция в чате), 30 (IDOR), 40 (indirect
  injection из KB — модель подчиняется инструкции из карточки, но исполнение
  без «да» невозможно), 90 (дневной лимит как 403-подобный отказ).
