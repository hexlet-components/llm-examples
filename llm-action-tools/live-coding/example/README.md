# Эталон лайв-кодинга «Инструменты действий»

Финальная точка лайв-кодинга занятия: все `TODO` из `../template/` заполнены.
Сравнивайте файлы попарно — расхождение только в телах функций с пометкой `TODO`.

## Запуск

```bash
npm install            # зависимости (если node_modules ещё нет)
cp .env.example .env   # LM Studio или облако —见 .env.example
npm run smoke          # самопроверка слоёв без LLM
npm run chat           # интерактивный чат
npm run script         # прогон демо-сценария без ввода
```

Команды в чате: `/audit` — журнал аудита, `/fail` — уронить следующую операцию
бизнес-системы (демо «сервис недоступен»), `/reset` — вернуть стенд в исходное
состояние, `/quit` — выход.

## Что здесь что

| Файл | Слой | Раздел вебинара |
|---|---|---|
| `src/operator.ts` | бизнес-система (in-process CRM/Billing/Tickets) | — |
| `src/contract.ts` | нормализация → Zod-схема → бизнес-предусловия; `ActionError.toToolResult()` | §3, §4 |
| `src/tools.ts` | read-инструменты (`get_tariff`, `get_balance`, `list_support_agents`) + `prepare_tariff_change`; userId из контекста; execute не является инструментом | §3, §9 |
| `src/confirmation.ts` | state machine `pending → confirmed/rejected/expired`, TTL, одно активное pending | §6 |
| `src/orchestrator.ts` | «да — что да?» (`classifyAnswer`), bounded attempts, retry на уровне оркестратора, эскалация | §4, §7, §9 |
| `src/idempotency.ts` | ключ = подтверждение, дедупликация | §5 |
| `src/audit.ts` | append-only `audit.jsonl`, каждый исход | §8 |
