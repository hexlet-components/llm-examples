"""Smoke-проверка без LLM: слои работают как обычный код.

Запуск (из папки ДЗ):

    python -m agent.smoke

Что видно: контракт возвращает все коды ошибок с подсказками и плоским
to_tool_result; подтверждение — state machine с TTL; идемпотентность
подавляет дубль и не запирает неудачу; retry даёт один повтор на
инфраструктурный сбой и честный отказ после второго. Состояние банка
smoke вернёт к исходному.
"""
from __future__ import annotations

import asyncio

from agent import bank
from agent.hw_confirmation import InvalidTransitionError
from agent.hw_contract import ActionError
from agent import hw_confirmation, hw_contract, hw_idempotency, hw_orchestrator

RESULTS: list[tuple[str, bool, str]] = []


def check(name: str, fn) -> None:
    try:
        fn()
        RESULTS.append((name, True, ""))
    except NotImplementedError as e:
        RESULTS.append((name, False, f"не заполнено: {e}"))
    except AssertionError as e:
        RESULTS.append((name, False, str(e) or "проверка не сошлась"))
    except Exception as e:  # noqa: BLE001 — smoke показывает любую поломку
        RESULTS.append((name, False, f"{type(e).__name__}: {e}"))


def _raises(code: str, fn) -> ActionError:
    try:
        fn()
    except ActionError as e:
        assert e.code == code, f"ожидали {code}, получили {e.code}"
        return e
    raise AssertionError(f"ожидали ActionError {code}, исключения не было")


def contract_checks() -> None:
    recipients = bank.recipients("u_1001")

    e = _raises("unknown_recipient", lambda: hw_contract.normalize_recipient("масе", recipients))
    assert "available" in e.to_tool_result(), "в unknown_recipient должен быть available"
    assert any("Мария" in n for n in e.to_tool_result()["available"])

    e = _raises("ambiguous_recipient", lambda: hw_contract.normalize_recipient("василию", recipients))
    assert len(e.to_tool_result()["matches"]) == 2, "«василию» должен подходить двоим"

    r = hw_contract.normalize_recipient("Васе", recipients)
    assert r.name == "Василий Петров"
    r = hw_contract.normalize_recipient("василию петрову", recipients)
    assert r.name == "Василий Петров", "падежи не должны мешать подбору"

    assert hw_contract.normalize_amount("5к") == 5000
    assert hw_contract.normalize_amount("12 000 рублей") == 12000
    assert hw_contract.normalize_amount("1,5 тысячи") == 1500
    _raises("invalid_amount", lambda: hw_contract.normalize_amount("много"))

    acc = bank.get_account("u_1001")
    e = _raises("insufficient_funds", lambda: hw_contract.check_business_rules(recipients[2], 999999, acc))
    assert "balance" in e.details
    e = _raises("daily_limit_exceeded", lambda: hw_contract.check_business_rules(recipients[2], 9000, acc))
    assert e.details["remaining"] == acc.daily_limit - acc.spent_today
    hw_contract.check_business_rules(recipients[2], 100, acc)  # допустимый перевод проходит


def confirmation_checks() -> None:
    store = hw_confirmation.ConfirmationStore()
    p = store.create("transfer", {"recipient_name": "Мария Иванова", "amount": 100})
    assert store.active is p
    confirmed = store.confirm(p.id)
    assert confirmed.state == "confirmed"
    try:
        store.confirm(p.id)
        raise AssertionError("повторный confirm должен упасть InvalidTransitionError")
    except InvalidTransitionError:
        pass
    assert store.last_confirmed is p, "last_confirmed нужен для идемпотентного повтора «да»"

    store2 = hw_confirmation.ConfirmationStore()
    p2 = store2.create("transfer", {"recipient_name": "Иван Кузнецов", "amount": 200})
    store2.force_expire()
    taken = store2.take_expired()
    assert taken is not None and taken.state == "expired"
    assert store2.take_expired() is None, "истёкшее отдаётся один раз"
    assert store2.active is None and store2.last_confirmed is None


def idempotency_checks() -> None:
    async def run() -> None:
        store = hw_idempotency.IdempotencyStore()
        calls = {"n": 0}

        async def op():
            calls["n"] += 1
            return hw_orchestrator.ExecutionResult(ok=True, before=1, after=2)

        first = await store.execute("transfer:conf_1", op)
        second = await store.execute("transfer:conf_1", op)
        assert not first.duplicate and second.duplicate, "повторный ключ → duplicate"
        assert calls["n"] == 1, "дубль не должен запускать операцию второй раз"

        async def bad():
            return hw_orchestrator.ExecutionResult(ok=False, detail="процессинг недоступен")

        await store.execute("transfer:conf_2", bad)
        again = await store.execute("transfer:conf_2", bad)
        assert not again.duplicate, "неудача не должна запираться ключом"

    asyncio.run(run())


def retry_checks() -> None:
    async def run() -> None:
        state = {"calls": 0}

        async def flaky() -> hw_orchestrator.ExecutionResult:
            state["calls"] += 1
            if state["calls"] == 1:
                raise bank.ProcessingUnavailableError("сбой")
            return hw_orchestrator.ExecutionResult(ok=True)

        res = await hw_orchestrator.with_one_retry(flaky)
        assert res.ok and state["calls"] == 2, "один сбой → один повтор → успех"

        async def dead() -> hw_orchestrator.ExecutionResult:
            raise bank.ProcessingUnavailableError("сбой")

        res = await hw_orchestrator.with_one_retry(dead)
        assert not res.ok, "второй сбой → честный отказ (ok=False)"

        async def broken():
            raise ValueError("не инфраструктурная ошибка")

        try:
            await hw_orchestrator.with_one_retry(broken)
            raise AssertionError("чужие исключения должны пробрасываться")
        except ValueError:
            pass

    asyncio.run(run())


def bank_checks() -> None:
    acc = bank.get_account("u_1001")
    bank.fail_next(1)
    try:
        bank.transfer("u_1001", "r_3", 100)
        raise AssertionError("fail_next должен ронять transfer")
    except bank.ProcessingUnavailableError:
        pass
    res = bank.transfer("u_1001", "r_3", 100)
    assert res["after"] == acc.balance - 100
    assert bank.transfer_calls() == 2


def classify_checks() -> None:
    assert hw_orchestrator.classify_answer("да, подтверждаю") == "yes"
    assert hw_orchestrator.classify_answer("нет, не надо") == "no"
    assert hw_orchestrator.classify_answer("позовите оператора") == "operator"
    assert hw_orchestrator.classify_answer("какой у меня баланс?") == "topic"


def main() -> None:
    check("контракт: коды ошибок и подсказки", contract_checks)
    check("подтверждение: state machine и TTL", confirmation_checks)
    check("идемпотентность: дубль подавлен, неудача не заперта", idempotency_checks)
    check("retry: один повтор, потом честный отказ", retry_checks)
    check("банк: fail_next и перевод", bank_checks)
    check("классификация ответов", classify_checks)
    bank.reset()  # smoke не оставляет следов в состоянии стенда

    print()
    ok = True
    for name, passed, note in RESULTS:
        mark = "✓" if passed else "✗"
        suffix = f" — {note}" if note else ""
        print(f"  {mark} {name}{suffix}")
        ok = ok and passed
    print(f"\n{'smoke: всё зелёное' if ok else 'smoke: есть красное — см. ✗ выше'}")
    raise SystemExit(0 if ok else 1)


if __name__ == "__main__":
    main()
