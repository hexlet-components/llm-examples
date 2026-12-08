/**
 * Контракт действия change_tariff (описание §3).
 *
 * Готово: схема инструмента, словарь алиасов, ActionError с машинно-читаемым
 * toToolResult(). На вебинаре пишем только бизнес-логику проверки:
 *
 *   TODO 1a — normalizeTariff: «игровой» / «Gaming 2024» → тариф «Игровой»;
 *             не нашли — ActionError('unknown_tariff') с details.available.
 *   TODO 1b — checkBusinessRules: тот же тариф → 'same_tariff';
 *             архивный (availableForSwitch === false) → 'tariff_not_available'.
 */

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

// Слой 1: словарь нормализации — как пользователь ни написал, будет канонический id.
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
  throw new Error('TODO 1a: привести raw к каноническому тарифу через ALIASES/TARIFFS; не нашли — ActionError unknown_tariff с available');
}

// Слой 3: бизнес-предусловия — правила, которые не выразить типами.
export function checkBusinessRules(currentTariffId: string, target: Tariff): void {
  throw new Error('TODO 1b: same_tariff и tariff_not_available');
}

export const switchableTariffNames = (): string[] => TARIFFS.filter((t) => t.availableForSwitch).map((t) => t.name);
