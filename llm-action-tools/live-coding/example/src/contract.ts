// Контракт действия change_tariff: нормализация → схема → бизнес-предусловия.
// Ошибки — машинно-читаемые (toToolResult): модель читает их и исправляет вызов.

import { z } from 'zod';
import { type Tariff, TARIFFS } from './operator.ts';

export class ActionError extends Error {
  constructor(
    public readonly code: 'unknown_tariff' | 'same_tariff' | 'tariff_not_available',
    message: string,
    public readonly details: Record<string, unknown> = {},
  ) {
    super(message);
  }

  toToolResult(): Record<string, unknown> {
    return { error: this.code, message: this.message, ...this.details };
  }
}

// Слой 2: типизированная схема инструмента — поля и ограничения видны модели.
export const prepareTariffChangeInput = z.object({
  tariff: z.string().describe('Название тарифа, как его назвал пользователь'),
});

// Слой 1: нормализация аргументов — как пользователь ни написал, будет канонический тариф.
const ALIASES: Record<string, string> = {
  'базовый': 'basic',
  'basic': 'basic',
  'игровой': 'gaming',
  'gaming': 'gaming',
  'семейный': 'family',
  'family': 'family',
  'про': 'legacy_pro',
  'pro': 'legacy_pro',
  'архивный': 'legacy_pro',
  'про (архивный)': 'legacy_pro',
};

export function normalizeTariff(raw: string): Tariff {
  const key = raw.trim().toLowerCase().replace(/\s+/g, ' ');
  const id =
    ALIASES[key] ??
    TARIFFS.find((t) => t.name.toLowerCase() === key)?.id ??
    Object.entries(ALIASES).find(([alias]) => key.startsWith(alias))?.[1];
  const tariff = TARIFFS.find((t) => t.id === id);
  if (!tariff) {
    throw new ActionError('unknown_tariff', `Тарифа «${raw}» нет в каталоге`, {
      available: switchableTariffNames(),
    });
  }
  return tariff;
}

// Слой 3: бизнес-предусловия — правила, которые не выразить типами.
export function checkBusinessRules(currentTariffId: string, target: Tariff): void {
  if (target.id === currentTariffId) {
    throw new ActionError('same_tariff', 'У вас уже подключён этот тариф', { current: currentTariffId });
  }
  if (!target.availableForSwitch) {
    throw new ActionError('tariff_not_available', `Тариф «${target.name}» архивный — переход на него закрыт`, {
      tariff: target.name,
      available: switchableTariffNames(),
    });
  }
}

export const switchableTariffNames = (): string[] => TARIFFS.filter((t) => t.availableForSwitch).map((t) => t.name);
