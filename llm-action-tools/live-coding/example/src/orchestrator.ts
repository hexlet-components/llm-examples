// Оркестратор: цикл чата, привязка «да» к pending-действию, исполнение, эскалация.
// «Да — что да?» — это детерминированный код (classifyAnswer), а не LLM.

import { run } from '@openai/agents';
import type { Agent, AgentInputItem } from '@openai/agents';
import * as operator from './operator.ts';
import { appendAudit } from './audit.ts';
import { confirmationKey } from './idempotency.ts';
import { MAX_CLARIFICATIONS, type PendingAction } from './confirmation.ts';
import type { AppContext } from './tools.ts';

export interface TurnOutput {
  reply: string;
  trace: string[];
  thread: AgentInputItem[];
}

export type AnswerKind = 'yes' | 'no' | 'operator' | 'topic' | 'other';

const YES = ['да', 'давай', 'конечно', 'подтверждаю', 'согласен', 'согласна', 'ага', 'угу', 'ладно', 'меняй', 'меняйте', 'ок', 'ok'];
const NO = ['нет', 'не', 'неа', 'отменить', 'отмена', 'верни', 'верните', 'не хочу', 'не надо', 'не нужно'];
const OPERATOR = ['оператор', 'человек', 'менеджер', 'поддержку', 'поддержка', 'живого'];
const TOPIC = ['баланс', 'тариф', 'минут', 'гб', 'гигабайт', 'спишет', 'списан', 'списание', 'услуг', 'сколько', 'остатк'];

export function classifyAnswer(text: string): AnswerKind {
  const tokens = text
    .toLowerCase()
    .replace(/[^a-zа-яё0-9 ]/gi, ' ')
    .split(/\s+/)
    .filter(Boolean);
  const match = (words: string[]): boolean =>
    words.some((w) => (w.includes(' ') ? text.toLowerCase().includes(w) : tokens.includes(w)));
  if (match(OPERATOR)) return 'operator';
  if (match(YES)) return 'yes';
  if (match(NO)) return 'no';
  if (match(TOPIC)) return 'topic';
  return 'other';
}

export async function runTurn(
  app: AppContext,
  agent: Agent<AppContext>,
  thread: AgentInputItem[],
  userText: string,
): Promise<TurnOutput> {
  const pending = app.confirmations.active;

  if (!pending) {
    // Повторное «да» в окне TTL после исполнения — это повторная доставка того же
    // подтверждения (двойной тап, дубликат сообщения), а не новое согласие.
    const last = app.confirmations.lastConfirmed;
    if (last && classifyAnswer(userText) === 'yes') {
      return executeChange(app, last, thread);
    }
  }

  if (pending) {
    const answer = classifyAnswer(userText);

    if (answer === 'yes') {
      const confirmed = app.confirmations.confirm(pending.id);
      return executeChange(app, confirmed, thread);
    }

    if (answer === 'no') {
      const rejected = app.confirmations.reject(pending.id);
      appendAudit({
        who: app.userId,
        what: 'change_tariff',
        outcome: 'rejected_by_user',
        args: rejected.args,
        detail: 'пользователь ответил «нет» на карточке подтверждения',
      });
      return {
        reply: `Отменяю: тариф «${rejected.args.tariffName}» не подключался, ничего не изменилось.`,
        trace: [],
        thread,
      };
    }

    if (answer === 'operator') {
      app.confirmations.reject(pending.id);
      const reply = await escalate(app, 'пользователь просит оператора при активном подтверждении', `Смена тарифа на «${pending.args.tariffName}» не подтверждена.`);
      return { reply, trace: [], thread };
    }

    if (answer === 'other') {
      const attempts = app.confirmations.noteClarification(pending);
      if (attempts >= MAX_CLARIFICATIONS) {
        app.confirmations.reject(pending.id);
        const reply = await escalate(app, 'исчерпаны уточнения подтверждения', `Переспросили ${attempts} раз(а) про смену тарифа на «${pending.args.tariffName}».`);
        return { reply, trace: [], thread };
      }
      return {
        reply: `Уточню: вы подтверждаете смену тарифа на «${pending.args.tariffName}»? Ответьте «да» или «нет».`,
        trace: [],
        thread,
      };
    }
    // answer === 'topic': вопрос о другом — обслуживаем агентом, pending живёт до TTL.
  }

  const result = await run(agent, thread.concat({ role: 'user', content: userText }), {
    context: app,
    maxTurns: 8,
  });
  const trace: string[] = [];
  for (const item of result.newItems) {
    if (item.type === 'tool_call_item' && item.rawItem.type === 'function_call') {
      trace.push(item.rawItem.name ?? item.rawItem.callId);
    }
  }
  return { reply: result.finalOutput ?? '(модель не ответила)', trace, thread: result.history };
}

type ChangeOutcome = { ok: true; before: string; after: string } | { ok: false; detail: string };

async function executeChange(app: AppContext, confirmed: PendingAction, thread: AgentInputItem[]): Promise<TurnOutput> {
  const key = confirmationKey(confirmed);

  // Исполнение — через idempotency key: повторное «да» не выполняет операцию дважды.
  const stored = await app.idempotency.execute(key, () =>
    withOneRetry(async () => {
      const { before, after } = operator.applyTariffChange(app.userId, confirmed.args.tariffId);
      return { ok: true as const, before, after };
    }),
  );

  if (stored.duplicate) {
    appendAudit({
      who: app.userId,
      what: 'change_tariff',
      outcome: 'duplicate_suppressed',
      args: confirmed.args,
      idempotencyKey: key,
      detail: 'повторное подтверждение — операция не выполнялась второй раз',
    });
    return {
      reply: `Это подтверждение уже исполнено: тариф «${confirmed.args.tariffName}» подключён ранее. Второй раз операция не выполнялась.`,
      trace: [],
      thread,
    };
  }

  const outcome = stored.result;
  if (!outcome.ok) {
    appendAudit({
      who: app.userId,
      what: 'change_tariff',
      outcome: 'error',
      args: confirmed.args,
      idempotencyKey: key,
      detail: outcome.detail,
    });
    return {
      reply:
        'Не получилось: бизнес-система оператора сейчас недоступна, тариф не менялся. Попробуйте ещё раз через минуту — или напишите «оператор», я создам обращение с контекстом.',
      trace: [],
      thread,
    };
  }

  appendAudit({
    who: app.userId,
    what: 'change_tariff',
    outcome: 'executed',
    args: confirmed.args,
    before: outcome.before,
    after: outcome.after,
    idempotencyKey: key,
    detail: `подтверждение ${confirmed.id}`,
  });
  return {
    reply: `Готово: тариф ${outcome.before} → ${outcome.after}. Изменения вступят в силу с 1-го числа, разница спишется в следующем счёте.`,
    trace: [],
    thread,
  };
}

// Retry живёт на уровне оркестратора: один повтор на инфраструктурную ошибку.
async function withOneRetry(fn: () => Promise<{ ok: true; before: string; after: string }>): Promise<ChangeOutcome> {
  try {
    return await fn();
  } catch (e) {
    if (!(e instanceof operator.OperatorUnavailableError)) throw e;
    try {
      return await fn();
    } catch (e2) {
      if (e2 instanceof operator.OperatorUnavailableError) {
        return { ok: false, detail: 'бизнес-система недоступна после одного повтора' };
      }
      throw e2;
    }
  }
}

export async function escalate(app: AppContext, reason: string, dialogueSummary: string): Promise<string> {
  const { ticketId } = operator.createTicket(app.userId, `Смена тарифа: ${reason}`, dialogueSummary);
  appendAudit({ who: app.userId, what: 'escalate', outcome: 'escalated', detail: `${reason} · тикет ${ticketId}` });
  return `Передаю оператору: обращение ${ticketId} создано, в нём контекст диалога. Оператор продолжит с того же места — пересказывать не нужно.`;
}
