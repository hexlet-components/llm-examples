# Политики: Dogwood как сервис

На вебинаре «Права и безопасность действий» права собраны руками: allowlist
из claims, два барьера, лимиты — всё Python-код оркестратора (`live-coding/
agent/permissions.py`). Слайд 13 деки и статья AWS (перевод в «полезных
статьях» курса) показывают следующий шаг: те же правила выражаются
декларативно языком политик. Этот проект — живая демонстрация: **весь
write-путь решает Dogwood-политика**, а код агента только принуждает.

## Архитектура: PEP и PDP

```
 агент (agent.py) — точка принуждения (PEP)          policy_service.py — точка решения (PDP)
 ─────────────────────────────────────               ─────────────────────────────────────────
 read: локально (политика — про действия)            policies/tariff.dw      — правила write-пути
 prepare ──────── POST /authorize Prepare ────────►  policies/schema.cedarschema — действия
 «да» ─────────── POST /confirm ────────────────►    per-session NativeAuthorizer (dogwood-py)
 execute ──────── POST /authorize Execute ──────►    журнал решений policy_decisions.jsonl
        ◄──────── {decision: Allow|Deny, reason} ──  Deny = действие не происходит
```

Телеком-нить та же, что в лайв-кодинге: тарифы 440/590/890 ₽, подтверждение
«да — что да?», лимит 2 смены на сессию, пользователи anna (client с
tariffs:write), boris (client без write), olga (operator). LLM здесь нет
намеренно: фокус — детерминированные права, диалог задаётся сценариями.

## Правило → политика

| Правило (в лайв-кодинге — Python) | Здесь — policies/tariff.dw |
|---|---|
| write-операции только у клиента с tariffs:write (allowlist из claims) | `permit_prepare_client`: role/scope в `when` |
| идентичность — не аргумент (барьер 2, IDENTITY_ARGS) | guard `!(context.input has "user_id")` (и account/phone) |
| «да — что да?»: исполнение только по подтверждению той же карточки | `permit_confirm_after_prepare`, `permit_execute_confirmed`: `formerly within` по tariff+pending_id |
| TTL карточки (pending живёт 120 секунд) | окно `within` + сервисная wall-clock проверка (см. «Найденные ограничения») |
| лимит: не более 2 смен за сессию | `forbid_tariff_change_limit`: `count_within` по request-событиям |
| оператор не исполняет — только предложение | deny by default: нет подходящего permit |

Семантика Cedar сохранена: deny by default, `forbid` перекрывает `permit`.
Событие запроса пишется в историю политики даже при Deny — лимит считает и
отклонённые попытки (по статье AWS: rate limit по request-событиям держит и
конкурентные вызовы).

## Запуск

```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt

# терминал 1 — policy-сервис (валидирует политики на старте)
.venv/bin/python policy_service.py

# терминал 2 — проверки: replay по трейсам + live-сценарии
.venv/bin/python smoke.py

# терминал 2 — сценарии или живой REPL
.venv/bin/python agent.py --scenarios-all
.venv/bin/python agent.py --user anna      # /audit, /expire-confirm, /quit
```

## Runtime и честные оговорки

- `dogwood-py` (Apache-2.0, PyPI, wheels для macOS/Linux/Windows) —
  **неофициальный** PyO3-порт официального Rust reference-интерпретатора
  [dogwood-policy/dogwood](https://github.com/dogwood-policy/dogwood).
  Reference-код заявлен «не для прода»; production-аналог паттерна —
  AgentCore Policy (AWS). Для курса это честный способ потрогать язык.
- **Время живых событий**: биндинг не передаёт таймстемпы (все события
  получают ts=0), поэтому окна `within` в live-режиме не закрываются.
  Как обходим: TTL карточки (prepare → «да») дополнительно проверяет сервис
  по wall clock; сессионный лимит от этого только честнее — окно вырождается
  в «вся история authorizer'а», а authorizer один на сессию. Полная
  семантика окон закрыта replay-тестами (`smoke.py`, `data/traces/`), где
  `@<ts>` работает.
- **Фантомные подтверждения**: событие пишется в историю и при Deny, поэтому
  PDP не предлагает политике «да» без живой карточки — подтверждение без
  подготовленной карточки не является фактом. В проде эту роль играют
  response-события реальных инструментов (как ApproveSale в статье AWS) —
  биндинг их пока не умеет, это отражено в `/confirm`.
- **Вердикт — строка** (`Allow`/`Deny`/`NoDecision`): reason у Deny биндинг
  не отдаёт — причину синтезирует сервис из собственного журнала сессии
  (`policy_service._explain`).
- Один воркер uvicorn: authorizer однопоточный (PyO3 `unsendable`), история
  сессии живёт в процессе; несколько воркеров разорвут истории сессий.
- Субъектные факты (sub/role/scopes) PDP берёт из своего реестра стенда
  (`POST /session`). В бою они приехали бы из проверенного JWT — как
  demo-issuer в основном лайв-кодинге; атрибуты entity биндинг не передаёт,
  поэтому факты едут в `context.input`.

## Карта кода

| Файл | Что внутри |
|---|---|
| `policies/tariff.dw` | весь write-путь: permit Prepare / ConfirmCard / Execute + forbid-лимит |
| `policies/schema.cedarschema` | action schema: действия и закрытые input-типы |
| `policies/examples/*.dw` | примеры на остальные операторы статьи AWS (ниже) |
| `policy_service.py` | PDP: per-session authorizer'ы, /authorize, /confirm, TTL, reason, аудит |
| `agent.py` | PEP: сценарный агент, read локально, write через PDP |
| `smoke.py` | replay-тесты (окна TTL, лимит, deny by default) + примеры + live-сценарии + IDOR |
| `data/traces/*.log` | детерминированные трейсы для `native.replay` |
| `data/traces/examples/*.log` | трейсы примеров |
| `data/scenarios/*.yaml` | 5 сценариев: happy, лимит, TTL, оператор, клиент без scope |

## Примеры политик: остальные операторы статьи AWS

Рабочий `tariff.dw` покрывает `formerly` и `count_within`. Папка
`policies/examples/` (домен платных услуг, replay-тесты в smoke, часть 1b)
закрывает остальные макрооператоры статьи:

| Оператор | Файл | Правило | Трейс показывает |
|---|---|---|---|
| `count_distinct_within` | `examples/count_distinct.dw` | не более трёх **разных** услуг за сутки | четвёртая новая и повтор после неё — Deny; двойной платёж счётчик не растит |
| `sum_within` | `examples/sum_window.dw` | суточный бюджет подключений 1000 ₽ (по request-событиям) | 600 ₽ проходит, 500 и 300 поверх — Deny |
| `bind` | `examples/antipeak_bind.dw` | разовое подключение не дороже **завершённого** итога за сутки | 200 ≤ 300 — Allow; 500 > 300 — Deny; после завершения облака порог вырос до 500 |

Нюанс, который показывают примеры: агрегат по **request**-событиям включает
текущий запрос — так держатся rate limit и бюджет; агрегат по
**response**-событиям — «завершённый итог», с ним сравнивают сам запрос
(анти-пик). Response-события живут только в трейсах: живой контур через
PyO3-биндинг их записывать не умеет — ещё одна причина, почему примеры
проверяются replay'ем.

## Демо-пути

- «хочу Игровой» → карточка → «да» → «Готово»: цепочка prepare → ConfirmCard
  → Execute в `policy_decisions.jsonl` (`/audit` в REPL).
- Третья смена: `forbid_tariff_change_limit` → `Deny · session_limit`.
- `/expire-confirm` перед «да»: `Deny · confirmation_expired` — карточка
  умерла, «да» опоздало.
- `python agent.py --user olga` → «хочу поменять тариф»: `role_has_no_write`.
- `python agent.py --user boris`: `no_write_scope`.
- IDOR: идентификатор в аргументах — `identity_in_args` (smoke, live-часть).
