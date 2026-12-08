// Точка входа. В лайв-кодинге не трогаем.
//
//   npm run chat           — интерактивный чат (readline)
//   npm run script         — прогон демо-сценария без ввода (самопроверка)
//
// Команды в чате: /audit — журнал аудита, /fail — уронить следующую операцию,
//                  /reset — вернуть стенд в исходное состояние, /quit — выход.

import './setup.ts';
import * as readline from 'node:readline/promises';
import type { AgentInputItem } from '@openai/agents';
import * as operator from './operator.ts';
import { readAudit } from './audit.ts';
import { buildAgent, type AppContext } from './tools.ts';
import { ConfirmationStore } from './confirmation.ts';
import { IdempotencyStore } from './idempotency.ts';
import { runTurn } from './orchestrator.ts';

const app: AppContext = {
  userId: process.env.USER_ID ?? 'u_101',
  confirmations: new ConfirmationStore(),
  idempotency: new IdempotencyStore(),
};
const agent = buildAgent();
let thread: AgentInputItem[] = [];

function printAudit(): void {
  const records = readAudit();
  if (records.length === 0) {
    console.log('[audit] журнал пуст');
    return;
  }
  console.log('[audit]');
  for (const r of records) {
    const key = r.idempotencyKey ? ` key=${r.idempotencyKey}` : '';
    const ba = r.before ? ` ${String(r.before)}→${String(r.after)}` : '';
    console.log(`  ${r.ts} ${r.who} ${r.what} ${r.outcome}${ba}${key}${r.detail ? ` · ${r.detail}` : ''}`);
  }
}

async function turn(userText: string): Promise<void> {
  console.log(`\nвы> ${userText}`);
  try {
    const out = await runTurn(app, agent, thread, userText);
    thread = out.thread;
    if (out.trace.length > 0) console.log(`  [tools] ${out.trace.join(' → ')}`);
    console.log(`\nассистент> ${out.reply}\n`);
  } catch (err) {
    console.log(`\n[ошибка хода] ${err instanceof Error ? err.message : String(err)}`);
  }
}

async function handleCommand(cmd: string): Promise<boolean> {
  if (cmd === '/quit') return false;
  if (cmd === '/audit') printAudit();
  else if (cmd === '/fail') {
    operator.failNextOperation();
    console.log('[стенд] следующая операция бизнес-системы упадёт');
  } else if (cmd === '/reset') {
    operator.reset();
    thread = [];
    app.confirmations = new ConfirmationStore();
    app.idempotency = new IdempotencyStore();
    console.log('[стенд] сброшено: тариф, подтверждения, ключи, история');
  } else return true;
  return true;
}

const SCENARIO = [
  'какой у меня тариф?',
  'переведи меня на тариф турбо', // unknown_tariff → инструмент вернёт доступные
  'хочу Игровой', // prepare → карточка подтверждения
  'да', // исполнение + аудит
  'да', // повтор — idempotency: операция не выполняется второй раз
  'какой у меня тариф?', // теперь Игровой
  '/audit',
];

async function main(): Promise<void> {
  console.log(`ассистент чата оператора · модель ${process.env.MODEL ?? 'gemma-4-e4b-it'} (говорите по-русски; /quit — выход)\n`);
  if (process.argv.includes('--script')) {
    for (const line of SCENARIO) {
      if (line.startsWith('/')) {
        await handleCommand(line);
        continue;
      }
      await turn(line);
    }
    return;
  }
  const rl = readline.createInterface({ input: process.stdin, output: process.stdout });
  while (true) {
    const line = (await rl.question('вы> ')).trim();
    if (line === '') continue;
    if (line.startsWith('/')) {
      if (!(await handleCommand(line))) break;
      continue;
    }
    await turn(line);
  }
  rl.close();
}

main();
