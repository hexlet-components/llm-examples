// Бизнес-система оператора связи: in-process замена CRM / Billing / Tickets.
// В лайв-кодинге не трогаем: это «тот самый сервис», к которому оркестратор ходит за данными.
// Демо-переключатели внизу файла: failNextOperation() и reset().

export interface Tariff {
  id: string;
  name: string;
  priceRub: number;
  perks: string[];
  availableForSwitch: boolean;
}

export const TARIFFS: Tariff[] = [
  { id: 'basic', name: 'Базовый', priceRub: 590, perks: ['10 ГБ', '200 минут'], availableForSwitch: true },
  { id: 'gaming', name: 'Игровой', priceRub: 730, perks: ['30 ГБ', 'пакет игр 6 ГБ'], availableForSwitch: true },
  { id: 'family', name: 'Семейный', priceRub: 950, perks: ['50 ГБ', '700 минут'], availableForSwitch: true },
  { id: 'legacy_pro', name: 'Про (архивный)', priceRub: 690, perks: ['20 ГБ'], availableForSwitch: false },
];

const subscriber = {
  userId: 'u_101',
  name: 'Анна',
  tariffId: 'basic',
  balanceRub: 240,
};

// --- read-операции ---

export interface SupportAgent {
  id: string;
  name: string;
  specialty: string;
  status: 'free' | 'busy';
}

const supportAgents: SupportAgent[] = [
  { id: 'ag_1', name: 'Мария', specialty: 'тарифы и списания', status: 'free' },
  { id: 'ag_2', name: 'Дмитрий', specialty: 'услуги и подписки', status: 'busy' },
  { id: 'ag_3', name: 'Ольга', specialty: 'сложные случаи и жалобы', status: 'free' },
];

export class OperatorUnavailableError extends Error {
  readonly code = 'operator_unavailable' as const;
  constructor() {
    super('Бизнес-система оператора временно недоступна');
  }
}

export class ForbiddenError extends Error {
  readonly code = 'forbidden' as const;
  constructor() {
    super('Абонент не найден или недоступен для этого пользователя');
  }
}

let failNext = false;
let applyCallCount = 0;
let ticketSeq = 100;

function assertOwn(userId: string): void {
  if (userId !== subscriber.userId) throw new ForbiddenError();
}

// --- read-операции ---

export function getTariff(userId: string): { id: string; name: string; priceRub: number; perks: string[] } {
  assertOwn(userId);
  const t = TARIFFS.find((x) => x.id === subscriber.tariffId)!;
  return { id: t.id, name: t.name, priceRub: t.priceRub, perks: [...t.perks] };
}

export function getBalance(userId: string): { balanceRub: number } {
  assertOwn(userId);
  return { balanceRub: subscriber.balanceRub };
}

export function getSupportAgents(userId: string): { agents: SupportAgent[] } {
  assertOwn(userId);
  return { agents: supportAgents.map((a) => ({ ...a })) };
}

// --- write-операции (исполнение — только из кода оркестратора) ---

export function applyTariffChange(userId: string, tariffId: string): { before: string; after: string } {
  assertOwn(userId);
  applyCallCount += 1;
  if (failNext) {
    failNext = false;
    throw new OperatorUnavailableError();
  }
  const before = TARIFFS.find((x) => x.id === subscriber.tariffId)!;
  const after = TARIFFS.find((x) => x.id === tariffId)!;
  subscriber.tariffId = after.id;
  return { before: before.name, after: after.name };
}

export function createTicket(userId: string, topic: string, context: string): { ticketId: string } {
  assertOwn(userId);
  ticketSeq += 1;
  return { ticketId: `t_${ticketSeq}` };
}

// --- демо-переключатели и служебное ---

export function failNextOperation(): void {
  failNext = true;
}

export function applyCalls(): number {
  return applyCallCount;
}

export function reset(): void {
  subscriber.tariffId = 'basic';
  failNext = false;
  applyCallCount = 0;
}
