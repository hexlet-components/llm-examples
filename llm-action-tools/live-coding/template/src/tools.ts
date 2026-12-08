// Инструменты агента (описание §3, prepare vs execute). Готово полностью.
// Бизнес-логика контракта, которую сюда вызывает prepare, — TODO 1 в contract.ts.
//
// Ключевые места для зала:
//   - userId приходит ИЗ КОНТЕКСТА рана, не из аргументов модели (anti-IDOR);
//   - prepare_tariff_change ничего не исполняет — только карточка;
//   - operator.applyTariffChange инструментом НЕ является: его вызывает
//     только код оркестратора — у модели нет инструмента исполнения.

import { Agent, tool } from '@openai/agents';
import { z } from 'zod';
import * as operator from './operator.ts';
import { prepareTariffChangeInput, normalizeTariff, checkBusinessRules, ActionError } from './contract.ts';
import type { ConfirmationStore } from './confirmation.ts';
import type { IdempotencyStore } from './idempotency.ts';
import { PENDING_TTL_MS } from './confirmation.ts';

export interface AppContext {
  userId: string;
  confirmations: ConfirmationStore;
  idempotency: IdempotencyStore;
}

const emptyParams = z.object({});

export const getTariffTool = tool<typeof emptyParams, AppContext>({
  name: 'get_tariff',
  description: 'Текущий тариф абонента: название, цена в месяц, что входит',
  parameters: emptyParams,
  execute: async (_args, rc) => operator.getTariff(rc!.context.userId),
});

export const getBalanceTool = tool<typeof emptyParams, AppContext>({
  name: 'get_balance',
  description: 'Баланс лицевого счёта абонента в рублях',
  parameters: emptyParams,
  execute: async (_args, rc) => operator.getBalance(rc!.context.userId),
});

export const listSupportAgentsTool = tool<typeof emptyParams, AppContext>({
  name: 'list_support_agents',
  description:
    'Дежурная смена операторов поддержки: имя, специализация, свободен ли сейчас. Для вопросов «кто ответит на моё обращение» и при передаче оператору.',
  parameters: emptyParams,
  execute: async (_args, rc) => operator.getSupportAgents(rc!.context.userId),
});

export const prepareTariffChangeTool = tool<typeof prepareTariffChangeInput, AppContext>({
  name: 'prepare_tariff_change',
  description:
    'Подготовить смену тарифа: проверить название, показать карточку (текущий → новый, разница цены). Ничего не исполняет — смена произойдёт только после явного «да» пользователя.',
  parameters: prepareTariffChangeInput,
  execute: async ({ tariff }, rc) => {
    const context = rc!.context;
    try {
      const target = normalizeTariff(tariff);
      const current = operator.getTariff(context.userId);
      checkBusinessRules(current.id, target);
      const pending = context.confirmations.create('change_tariff', {
        tariffId: target.id,
        tariffName: target.name,
      });
      return {
        pendingId: pending.id,
        card: {
          from: current.name,
          to: target.name,
          priceDiffRub: target.priceRub - current.priceRub,
          perks: target.perks,
          ttlSec: Math.round(PENDING_TTL_MS / 1000),
        },
        next: 'перескажи карточку и спроси подтверждение «да/нет»',
      };
    } catch (e) {
      // Ошибка контракта — машинно-читаемый tool result: сессия живёт, агент исправляет вызов.
      if (e instanceof ActionError) return e.toToolResult();
      throw e;
    }
  },
});

export function buildAgent(): Agent<AppContext> {
  return new Agent<AppContext>({
    name: 'Ассистент оператора',
    instructions: [
      'Ты — ассистент чата мобильного оператора.',
      'Отвечай на вопросы о тарифе и балансе через инструменты.',
      'Пользователь просит сменить тариф — вызывай prepare_tariff_change и пересказывай карточку: с какого тарифа на какой, разница в цене; спроси подтверждение «да/нет».',
      'Сама ты НЕ исполняешь смену тарифа: исполнение происходит после явного «да» пользователя, вне тебя.',
    ].join(' '),
    model: process.env.MODEL ?? 'gemma-4-e4b-it',
    tools: [getTariffTool, getBalanceTool, listSupportAgentsTool, prepareTariffChangeTool],
  });
}
