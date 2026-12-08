// Идемпотентность исполнения: повторный вызов с тем же ключом возвращает
// сохранённый результат и не запускает операцию второй раз.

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
    if (this.ops.has(key)) {
      return { duplicate: true, result: this.ops.get(key) as T };
    }
    const result = await fn();
    this.ops.set(key, result);
    return { duplicate: false, result };
  }
}

export function confirmationKey(p: PendingAction): string {
  return `change_tariff:${p.id}`;
}
