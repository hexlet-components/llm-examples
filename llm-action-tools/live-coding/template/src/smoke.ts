// Самопроверка слоёв без LLM: контракт, state machine, idempotency, аудит.
// Запуск: npm run smoke. В шаблоне падает на TODO — зелёным станет по мере шагов.

import assert from 'node:assert/strict';
import { unlinkSync } from 'node:fs';
import * as operator from './operator.ts';
import { TARIFFS } from './operator.ts';
import { normalizeTariff, checkBusinessRules, ActionError } from './contract.ts';
import { ConfirmationStore, InvalidTransitionError } from './confirmation.ts';
import { IdempotencyStore, confirmationKey } from './idempotency.ts';
import { appendAudit, readAudit } from './audit.ts';

operator.reset();
try {
  unlinkSync('audit.jsonl');
} catch {
  /* журнала ещё нет — ок */
}

// --- read: список агентов поддержки ---
assert.equal(operator.getSupportAgents('u_101').agents.length, 3);
assert.ok(operator.getSupportAgents('u_101').agents.some((a) => a.status === 'free'));
assert.throws(() => operator.getSupportAgents('u_999'), operator.ForbiddenError);
console.log('support agents: ok');

// --- TODO 1: контракт ---
assert.equal(normalizeTariff('игровой').id, 'gaming');
assert.equal(normalizeTariff('Gaming 2024').id, 'gaming');
assert.equal(normalizeTariff('  БАЗОВЫЙ ').id, 'basic');
assert.throws(() => normalizeTariff('турбо'), (e: unknown) => e instanceof ActionError && e.code === 'unknown_tariff');
assert.throws(() => normalizeTariff('нет такого'), (e: unknown) => e instanceof ActionError && e.details.available !== undefined);

const gaming = TARIFFS.find((t) => t.id === 'gaming')!;
const basic = TARIFFS.find((t) => t.id === 'basic')!;
const legacy = TARIFFS.find((t) => t.id === 'legacy_pro')!;
checkBusinessRules('basic', gaming); // допустимо — не бросает
assert.throws(() => checkBusinessRules('basic', basic), (e: unknown) => e instanceof ActionError && e.code === 'same_tariff');
assert.throws(() => checkBusinessRules('basic', legacy), (e: unknown) => e instanceof ActionError && e.code === 'tariff_not_available');
console.log('contract: ok');

// --- TODO 3: state machine подтверждения ---
{
  const store = new ConfirmationStore();
  const p = store.create('change_tariff', { tariffId: 'gaming', tariffName: 'Игровой' });
  assert.equal(store.active?.id, p.id);
  const confirmed = store.confirm(p.id);
  assert.equal(confirmed.state, 'confirmed');
  assert.equal(store.active, null);
  assert.throws(() => store.confirm(p.id), InvalidTransitionError); // подтверждать дважды нельзя

  const store2 = new ConfirmationStore();
  const p2 = store2.create('change_tariff', { tariffId: 'gaming', tariffName: 'Игровой' });
  p2.expiresAt = Date.now() - 1; // TTL истёк
  assert.equal(store2.active, null); // активного больше нет
  assert.throws(() => store2.confirm(p2.id), InvalidTransitionError); // expired не подтверждается

  const store3 = new ConfirmationStore();
  const p3 = store3.create('change_tariff', { tariffId: 'gaming', tariffName: 'Игровой' });
  store3.confirm(p3.id);
  assert.equal(store3.lastConfirmed?.id, p3.id); // свежее подтверждение видно для повтора «да»
  p3.expiresAt = Date.now() - 1;
  assert.equal(store3.lastConfirmed, null); // окно повтора закрылось
}
console.log('confirmation: ok');

// --- TODO 5: idempotency ---
{
  operator.reset();
  const idem = new IdempotencyStore();
  const store = new ConfirmationStore();
  const pending = store.create('change_tariff', { tariffId: 'gaming', tariffName: 'Игровой' });
  const key = confirmationKey(pending);
  const first = await idem.execute(key, () => Promise.resolve(operator.applyTariffChange('u_101', 'gaming')));
  const second = await idem.execute(key, () => Promise.resolve(operator.applyTariffChange('u_101', 'gaming')));
  assert.equal(first.duplicate, false);
  assert.equal(second.duplicate, true);
  assert.equal(first.result.after, second.result.after);
  assert.equal(operator.applyCalls(), 1, 'операция выполнена ровно один раз');
  operator.reset();
}
console.log('idempotency: ok');

// --- TODO 6: аудит ---
{
  const before = readAudit().length;
  appendAudit({ who: 'u_101', what: 'change_tariff', outcome: 'executed', args: { tariffId: 'gaming' }, before: 'Базовый', after: 'Игровой', idempotencyKey: 'change_tariff:t1' });
  const records = readAudit();
  assert.equal(records.length, before + 1);
  const last = records[records.length - 1];
  assert.equal(last.outcome, 'executed');
  assert.equal(last.after, 'Игровой');
  assert.ok(last.ts.length > 0);
}
console.log('audit: ok');

console.log('\nsmoke: OK — все слои работают');
