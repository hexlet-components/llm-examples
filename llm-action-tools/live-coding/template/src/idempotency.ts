/**
 * Идемпотентность исполнения (описание §5).
 *
 * Готово: ключ операции (идентификатор подтверждённого намерения).
 * На вебинаре пишем ядро:
 *
 *   TODO 5 — execute: повторный вызов с тем же ключом возвращает сохранённый
 *            результат первого (duplicate: true) и НЕ запускает операцию повторно.
 */

import type { PendingAction } from './confirmation.ts';

export interface StoredResult<T> {
  duplicate: boolean;
  result: T;
}

export class IdempotencyStore {
  private readonly ops = new Map<string, unknown>();

  get size(): number {
    return this.ops.size;
  }

  has(key: string): boolean {
    return this.ops.has(key);
  }

  async execute<T>(key: string, fn: () => Promise<T>): Promise<StoredResult<T>> {
    throw new Error('TODO 5: дедупликация по ключу — повтор возвращает сохранённый результат');
  }
}

export function confirmationKey(p: PendingAction): string {
  return `change_tariff:${p.id}`;
}
