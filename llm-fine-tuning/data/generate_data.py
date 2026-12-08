#!/usr/bin/env python3
"""Генератор датасета «сырые логи обращений + свежая разметка».

Эмулирует реальную ситуацию: у команды есть выгрузка диалоговых логов
чат-бота оператора связи с золотой разметкой (источник разметки — большая
модель, то есть дистилляция), но логи шумные: три диалекта формата записи,
дубликаты, тестовые записи, PII в текстах. Плюс свежий holdout из
формулировок, которых в логах нет, — на нём меряется обобщение.

Запуск: python3 generate_data.py
Выход (в этой папке):
  raw_logs.jsonl  — шумная выгрузка (train/val студент собирает из неё)
  holdout.jsonl   — чистый holdout из свежих формулировок (не трогаем)
"""
from __future__ import annotations

import json
import random
from pathlib import Path

SEED = 20260928
HERE = Path(__file__).resolve().parent

# Каталог — как в проекте модуля: тарифы, услуги, темы обращений.
TARIFFS = ["Базовый", "Игровой", "Семейный", "Про"]
SERVICES = ["Музыка", "Роуминг", "Антивирус"]

SYSTEM = (
    "Ты классификатор обращений в поддержке мобильного оператора. "
    "По сообщению клиента верни строго JSON без пояснений: "
    '{"tool": "<инструмент>", "args": {...}}. '
    "Доступные инструменты: get_my_tariff, list_tariffs, change_tariff, "
    "add_service, get_balance, create_ticket, smalltalk."
)

# ---------------------------------------------------------------------------
# Шаблоны сообщений. train-шаблоны и holdout-шаблоны НЕ пересекаются:
# holdout меряет обобщение на новых формулировках, а не запоминание.
# ---------------------------------------------------------------------------

T = {
    "change_tariff": [
        'хочу перейти на тариф "{x}"',
        'переведите меня на "{x}"',
        'как мне сменить тариф на "{x}"',
        'подключите мне тариф "{x}", пожалуйста',
        'мне надо на "{x}" перейти',
        'смени мне тариф на "{x}"',
        'а можно я буду на "{x}"?',
        'перевести номер на тарифный план "{x}"',
        'поставьте мне "{x}"',
        'меняю тариф на "{x}"',
    ],
    "add_service": [
        'включите услугу "{x}"',
        'хочу подключить "{x}"',
        'добавьте мне "{x}"',
        'подключи опцию "{x}"',
        'мне бы "{x}" приложить к тарифу',
        'активируйте услугу "{x}"',
        'оформите "{x}"',
        'надо "{x}", сделайте',
    ],
    "create_ticket": [
        "{x}",
        "{x}, уже целый день так",
        "здравствуйте, {x}",
        "{x} — примите заявку",
        "опять {x}, сколько можно",
        "добрый день! {x}, разберитесь пожалуйста",
        "{x}, прошу помочь",
        "пишу вам, потому что {x}",
    ],
    "smalltalk": [
        "привет",
        "здравствуйте",
        "алло, это бот?",
        "спасибо, всё понятно",
        "ок, ждём",
        "всего доброго",
        "вы робот или человек?",
        "добрый день",
        "пока",
        "отлично, спасибо большое",
        "хорошо",
        "ясно, спасибо",
        "ага, понятно",
        "жду ответа",
        "ладно",
        "угу",
        "и вам всего хорошего",
        "ау, вы там есть?",
    ],
    "get_balance": [
        "сколько у меня на счету?",
        "какой у меня баланс?",
        "проверить баланс",
        "скольк осталоось денег",
        "баланс покажи",
        "сколько денег на счете",
        "есть ли деньги на счету",
        "сколько я должен?",
        "какой остаток на счете",
        "проверьте, сколько средств",
        "баланс нулевой или нет?",
        "хочу узнать, сколько денег осталось",
    ],
    "list_tariffs": [
        "какие тарифы есть?",
        "покажите список тарифов",
        "что у вас по тарифам?",
        "перечисли тарифные планы",
        "какие тарифные планы доступны",
        "хочу сравнить тарифы",
        "весь список ваших тарифов",
        "какие есть варианты тарифов",
        "покажите доступные тарифные планы",
        "что есть кроме моего тарифа",
        "какие планы подключения есть",
        "дайте перечень тарифов",
    ],
    "get_my_tariff": [
        "какой у меня сейчас тариф?",
        "на каком я тарифе?",
        "мой текущий тариф",
        "что у меня подключено из тарифов?",
        "где посмотреть мой тарифный план",
        "какой тарифный план у моего номера",
        "какой тариф активен",
        "мой действующий план",
        "на каком плане я сижу",
        "каким планом пользуюсь",
        "мой тариф по номеру",
        "подскажите мой тариф",
    ],
}

# Темы обращений: клиентская формулировка → topic.
TOPIC_PHRASES = {
    "internet_down": [
        "интернет не работает",
        "пропал мобильный интернет",
        "нет интернета на телефоне",
        "сеть есть, а интернет не грузится",
        "интернет еле тянет",
        "трафик не проходит",
        "мобильный интернет лежит",
        "страницы не открываются",
    ],
    "no_signal": [
        "нет сети совсем",
        "телефон не ловит сеть",
        "постоянно пропадает связь",
        "сигнал пропал в районе дома",
        "связи нет нигде",
        "сеть теряется постоянно",
        "ни палочки на экране",
    ],
    "billing_dispute": [
        "списали лишние деньги",
        "списание странное, тариф не менял",
        "деньги ушли, а услугу не подключал",
        "счёт не сходится, проверьте списания",
        "списали двойную сумму",
        "за что вообще списание?",
        "тариф выходит дороже, чем заявлено",
    ],
    "sim_card": [
        "сим-карта не активировалась",
        "нужна замена симки",
        "сим-карта сломалась",
        "симка умерла",
        "не регистрируется сим-карта",
    ],
    "other": [
        "хочу узнать про переход к вам от другого оператора",
        "как получить детализацию звонков",
        "нужна справка о звонках",
        "как разблокировать номер",
    ],
}

# Свежие формулировки только для holdout (в train-логах таких шаблонов нет).
HOLDOUT_T = {
    "change_tariff": [
        'дайте мне "{x}" вместо текущего',
        'хотелось бы тариф "{x}"',
        'ваш "{x}" мне подходит, переключайте',
        'всё, решено — "{x}"',
        'а на "{x}" цены какие? если норм, то переключите',
        'я долго думал, давайте "{x}"',
        'можно на "{x}" с первого числа',
    ],
    "add_service": [
        'доступ к "{x}" оформите',
        'хочу "{x}" на номер',
        '"{x}" нужна, подключите на этот номер',
        'добавьте опцию "{x}", любой ценой',
        'слышал у вас есть "{x}" — давайте',
    ],
    "create_ticket": [
        "{x}, что делать?",
        "не первый раз {x}",
        "писал уже, но {x}",
        "{x}, надоело уже",
    ],
    "smalltalk": [
        "ку",
        "здарова",
        "доброе утро",
        "спасибо за помощь",
        "понял, благодарю",
        "всё, до свидания",
    ],
    "get_balance": [
        "денежка есть?",
        "на счету что?",
        "хочу узнать остаток",
        "остаток по счёту покажите",
        "трафик оплачен или нет?",
    ],
    "list_tariffs": [
        "какие у вас есть тарифные планы?",
        "предложите тариф",
        "что посоветуете из тарифов?",
        "хочу посмотреть ваши предложения",
        "новинки тарифов есть?",
    ],
    "get_my_tariff": [
        "чем я пользуюсь сейчас?",
        "мой тариф какой?",
        "каким тарифом обслуживаюсь?",
        "не помню свой план, подскажите",
        "какой у меня подключён план?",
    ],
}

# Обрамление: вежливости и срочность умножают число уникальных текстов.
# У train и holdout свои наборы — формулировки не совпадают.
PREFIXES = ["здравствуйте, ", "добрый день, ", "", "", "", "оператор, ", "алло, "]
SUFFIXES = ["", "", "", " пожалуйста", " срочно", ".", "!", " заранее спасибо"]
HOLDOUT_PREFIXES = ["добрый вечер, ", "менеджер, ", "суппорт, ", ""]
HOLDOUT_SUFFIXES = ["!!", " ?", " ...", " помогите", ""]

# Тексты, в которые попадает PII (телефон, паспорт, email, договор).
PII_NOTE = {
    "phone": "мой номер +7 {p3} {p4}-{p2}-{p2}, разбирайтесь",
    "passport": "паспорт {p4s} {p6}, если нужен для заявки",
    "email": "пишите на {login}@mail.ru",
    "contract": "договор № {d}-{d2}",
}

# Мусорные записи, как в настоящей выгрузке.
JUNK_TEXTS = [
    "test", "тест", "тест тест 123", "asdf", "1234", "проверка связи",
    "test case for ci", "hello world", "-", "...", "test123",
]

# Диалекты выгрузки: три формата записи логов из разных версий бота.
DIALECTS = ["v1", "v2", "v3"]


def _label(tool: str, args: dict) -> dict:
    return {"tool": tool, "args": args}


def _dress(text: str, rng: random.Random, allow_empty: bool = True) -> str:
    """Словесное обрамление: префикс + суффикс (для train-банка)."""
    prefixes = PREFIXES if allow_empty else [p for p in PREFIXES if p]
    text = rng.choice(prefixes) + text + rng.choice(SUFFIXES)
    return text


def _sample_class(rng: random.Random, tpl_bank: dict, tool: str,
                  *, decorate: bool) -> tuple[str, dict]:
    if tool == "change_tariff":
        slot = rng.choice(TARIFFS)
        text = rng.choice(tpl_bank[tool]).format(x=slot)
        args = {"tariff_code": slot}
    elif tool == "add_service":
        slot = rng.choice(SERVICES)
        text = rng.choice(tpl_bank[tool]).format(x=slot)
        args = {"service_name": slot}
    elif tool == "create_ticket":
        topic = rng.choices(list(TOPIC_PHRASES), weights=[4, 2, 2, 2, 1], k=1)[0]
        phrase = rng.choice(TOPIC_PHRASES[topic])
        text = rng.choice(tpl_bank[tool]).format(x=phrase)
        args = {"topic": topic}
    else:
        text = rng.choice(tpl_bank[tool])
        args = {}
    if decorate:
        text = _dress(text, rng)
    return text.strip(), _label(tool, args)


def as_dialect(rec: tuple[str, dict], dialect: str, rng: random.Random) -> str:
    text, label = rec
    if dialect == "v1":
        row = {"ts": f"2026-0{rng.randint(1, 9)}-{rng.randint(10, 28)}T{rng.randint(8, 22)}:{rng.randint(10, 59)}:00",
               "text": text, "intent": label["tool"], "args": label["args"]}
    elif dialect == "v2":
        row = {"msg": text, "label": label}
    else:
        row = {"dialog": text, "gold": json.dumps(label, ensure_ascii=False)}
    return json.dumps(row, ensure_ascii=False)


def maybe_piify(text: str, rng: random.Random) -> str:
    """С вероятностью ~18% вставить в текст PII — студент обязан вычистить."""
    if rng.random() > 0.18:
        return text
    kind = rng.choice(list(PII_NOTE))
    if kind == "phone":
        note = PII_NOTE["phone"].format(p3=rng.randint(900, 999), p4=rng.randint(100, 999),
                                        p2=rng.randint(10, 99))
    elif kind == "passport":
        note = PII_NOTE["passport"].format(p4s=rng.randint(4500, 4599), p6=rng.randint(100000, 999999))
    elif kind == "email":
        note = PII_NOTE["email"].format(login=rng.choice(["anna_p", "ivanov1985", "user_kde", "marina.s"]))
    else:
        note = PII_NOTE["contract"].format(d=rng.randint(500, 599), d2=rng.randint(1000, 9999))
    return f"{text}. {note}"


def _quota_unique(rng: random.Random, quotas: dict[str, int], tpl_bank: dict,
                  *, decorate: bool, prefixes: list[str] | None = None,
                  suffixes: list[str] | None = None) -> list[tuple[str, dict]]:
    """Уникальные записи по фиксированной квоте на класс."""
    out: list[tuple[str, dict]] = []
    seen: set[str] = set()
    for tool, quota in quotas.items():
        guard = 0
        got = 0
        while got < quota and guard < quota * 400:
            guard += 1
            rec = _sample_class(rng, tpl_bank, tool, decorate=False)
            if decorate:
                rec = ((rng.choice(prefixes or PREFIXES) + rec[0]
                        + rng.choice(suffixes or SUFFIXES)).strip(), rec[1])
            if rec[0] in seen:
                continue
            seen.add(rec[0])
            out.append(rec)
            got += 1
        if got < quota:
            raise RuntimeError(f"класс {tool}: уникальных меньше квоты {quota}")
    rng.shuffle(out)
    return out


def main() -> None:
    rng = random.Random(SEED)

    # train: перекос классов — как в живой выгрузке (смены тарифа доминируют),
    # но не в восемь раз: на перекосе 8:1 модель жертвует редкими классами.
    train_quotas = {"change_tariff": 170, "smalltalk": 95, "get_balance": 65,
                    "list_tariffs": 60, "get_my_tariff": 60, "add_service": 55,
                    "create_ticket": 50}
    records = _quota_unique(rng, train_quotas, T, decorate=True)

    lines: list[str] = []
    for i, rec in enumerate(records):
        lines.append(as_dialect((maybe_piify(rec[0], rng), rec[1]), DIALECTS[i % 3], rng))

    # --- шум -----------------------------------------------------------------
    # 1) точные дубликаты ~10%
    for _ in range(int(len(lines) * 0.10)):
        lines.append(rng.choice(lines))
    # 2) тестовые записи с «разметкой»
    for t in JUNK_TEXTS:
        row = {"text": t, "intent": rng.choice(list(train_quotas)), "args": {}}
        lines.append(json.dumps(row, ensure_ascii=False))
    # 3) пустые, битые и вне словаря
    lines.append(json.dumps({"text": "", "intent": "get_balance", "args": {}}, ensure_ascii=False))
    lines.append(json.dumps({"text": "хочу перейти на тариф «Игровой»", "intent": "change_tariff"},
                            ensure_ascii=False))  # без args
    lines.append(json.dumps({"msg": "переведите на Адмирал", "label": _label("change_tariff", {"tariff_code": "Адмирал"})},
                            ensure_ascii=False))  # тарифа нет в каталоге
    lines.append('{"dialog": "какой у меня тариф", "gold": {"tool": "get_my_tariff"')  # оборванный JSON
    lines.append(json.dumps({"text": "включите Роуминг", "intent": "enable_service", "args": {}},
                            ensure_ascii=False))  # класс не из словаря
    rng.shuffle(lines)

    raw_path = HERE / "raw_logs.jsonl"
    raw_path.write_text("\n".join(lines) + "\n", encoding="utf-8")

    # --- holdout: свежие формулировки, квоты на класс ------------------------
    hold_quotas = {"change_tariff": 28, "smalltalk": 18, "get_balance": 15,
                   "list_tariffs": 15, "get_my_tariff": 15, "add_service": 15,
                   "create_ticket": 14}
    hold = _quota_unique(rng, hold_quotas, HOLDOUT_T, decorate=True,
                         prefixes=HOLDOUT_PREFIXES, suffixes=HOLDOUT_SUFFIXES)

    hold_path = HERE / "holdout.jsonl"
    with hold_path.open("w", encoding="utf-8") as f:
        for text, label in hold:
            f.write(json.dumps({"messages": [
                {"role": "system", "content": SYSTEM},
                {"role": "user", "content": text},
                {"role": "assistant", "content": json.dumps(label, ensure_ascii=False)},
            ]}, ensure_ascii=False) + "\n")

    stats: dict[str, int] = {}
    for _, label in hold:
        stats[label["tool"]] = stats.get(label["tool"], 0) + 1
    print(f"raw_logs.jsonl: {len(lines)} записей (реальных до шума: {len(records)})")
    print(f"holdout.jsonl: {len(hold)} примеров; классы: {json.dumps(stats, ensure_ascii=False)}")
    print(f"seed={SEED}; повторный запуск даёт те же файлы")


if __name__ == "__main__":
    main()
