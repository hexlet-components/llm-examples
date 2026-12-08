// Подтверждение как state machine: pending → confirmed | rejected | expired.
// Подтверждение — состояние оркестратора, а не текст промпта.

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
    // Одно активное pending: новое намерение сбрасывает предыдущее.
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

  // Последнее подтверждённое намерение в пределах TTL: повторное «да» в этом окне —
  // повторная доставка того же подтверждения, а не новое согласие.
  get lastConfirmed(): PendingAction | null {
    const p = this.last;
    if (!p || p.state !== 'confirmed' || Date.now() > p.expiresAt) return null;
    return p;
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
    const p = this.current;
    if (!p || p.id !== id) throw new InvalidTransitionError('pending', to);
    this.expireIfNeeded(p);
    if (!TRANSITIONS[p.state].includes(to)) throw new InvalidTransitionError(p.state, to);
    p.state = to;
    if (to === 'confirmed') this.last = p;
    return p;
  }
}
