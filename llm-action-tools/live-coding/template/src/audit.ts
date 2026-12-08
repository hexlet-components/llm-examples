// Аудит: append-only журнал audit.jsonl. Каждый исход пути действия записывается:
// executed / rejected_by_user / rejected_by_contract / expired / duplicate_suppressed / escalated / error.
// Готово полностью — на вебинаре только демонстрируем (/audit) и разбираем запись.

import { appendFileSync, existsSync, readFileSync } from 'node:fs';

export type AuditOutcome =
  | 'executed'
  | 'rejected_by_user'
  | 'rejected_by_contract'
  | 'expired'
  | 'duplicate_suppressed'
  | 'escalated'
  | 'error';

export interface AuditRecord {
  ts: string;
  who: string;
  what: string;
  outcome: AuditOutcome;
  args?: unknown;
  before?: unknown;
  after?: unknown;
  idempotencyKey?: string;
  detail?: string;
}

const AUDIT_FILE = 'audit.jsonl';

export function appendAudit(rec: Omit<AuditRecord, 'ts'>): void {
  const full: AuditRecord = { ts: new Date().toISOString(), ...rec };
  appendFileSync(AUDIT_FILE, JSON.stringify(full) + '\n', 'utf8');
}

export function readAudit(): AuditRecord[] {
  if (!existsSync(AUDIT_FILE)) return [];
  return readFileSync(AUDIT_FILE, 'utf8')
    .split('\n')
    .filter((line) => line.trim() !== '')
    .map((line) => JSON.parse(line) as AuditRecord);
}
