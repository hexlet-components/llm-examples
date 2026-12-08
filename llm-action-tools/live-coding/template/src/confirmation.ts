/**
 * Подтверждение как state machine (описание §6–§7).
 *
 * Готово: словарь переходов TRANSITIONS, создание pending (одно активное —
 * новое сбрасывает предыдущее), TTL (expireIfNeeded), счётчик уточнений.
 * На вебинаре пишем инварианты:
 *
 *   TODO 3a — transition: переход только по списку TRANSITIONS, иначе
 *             InvalidTransitionError («подтвердить rejected» — ошибка, не «ну ладно»).
 *   TODO 3b — lastConfirmed: последнее подтверждённое в пределах TTL — окно, в котором
 *             повторное «да» трактуется как повторная доставка того же подтверждения.
 */

export type ConfirmationState = 'pending' | 'confirmed' | 'rejected' | 'expired';

export interface PendingAction {
  id: string;
  action: 'change_tariff';
  args: { tariffId: string; tariffName: string };
  state: ConfirmationState;
  createdAt: number;
  expiresAt: number;
  clarificationAttempts: number;
}

export const PENDING_TTL_MS = 60_000;
export const MAX_CLARIFICATIONS = 2;

export class InvalidTransitionError extends Error {
  constructor(public readonly from: ConfirmationState, public readonly to: ConfirmationState) {
    super(`Недопустимый переход подтверждения: ${from} → ${to}`);
  }
}

// Переходы заданы списком: подтвердить rejected или исполнить expired нельзя.
const TRANSITIONS: Record<ConfirmationState, ConfirmationState[]> = {
  pending: ['confirmed', 'rejected', 'expired'],
  confirmed: [],
  rejected: [],
  expired: [],
};

export class ConfirmationStore {
  private current: PendingAction | null = null;
  private last: PendingAction | null = null; // последнее подтверждённое — для идемпотентного повтора «да»
  private seq = 0;

  create(action: 'change_tariff', args: PendingAction['args']): PendingAction {
    this.seq += 1;
    const now = Date.now();
    this.current = {
      id: `conf_${this.seq}`,
      action,
      args,
      state: 'pending',
      createdAt: now,
      expiresAt: now + PENDING_TTL_MS,
      clarificationAttempts: 0,
    };
    return this.current;
  }

  get active(): PendingAction | null {
    const p = this.current;
    if (!p) return null;
    this.expireIfNeeded(p);
    return p.state === 'pending' ? p : null;
  }

  // TODO 3b: p.state === 'confirmed' и TTL окна ещё жив (Date.now() < p.expiresAt)?
  get lastConfirmed(): PendingAction | null {
    throw new Error('TODO 3b: последнее подтверждённое в пределах TTL (для повтора «да»)');
  }

  confirm(id: string): PendingAction {
    return this.transition(id, 'confirmed');
  }

  reject(id: string): PendingAction {
    return this.transition(id, 'rejected');
  }

  expireIfNeeded(p: PendingAction): PendingAction {
    if (p.state === 'pending' && Date.now() > p.expiresAt) {
      p.state = 'expired';
    }
    return p;
  }

  noteClarification(p: PendingAction): number {
    p.clarificationAttempts += 1;
    return p.clarificationAttempts;
  }

  private transition(id: string, to: ConfirmationState): PendingAction {
    throw new Error('TODO 3a: проверить id и список TRANSITIONS, сменить state; при to === "confirmed" запомнить в this.last');
  }
}
