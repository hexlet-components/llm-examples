// Подключение LLM: любой OpenAI-совместимый провайдер через base URL.
// В лайв-кодинге не трогаем — сконцентрированы на слоях действий.

import { readFileSync } from 'node:fs';
import OpenAI from 'openai';
import { setOpenAIAPI, setDefaultOpenAIClient, setTracingDisabled } from '@openai/agents';

function loadEnv(file = '.env'): void {
  let raw: string;
  try {
    raw = readFileSync(file, 'utf8');
  } catch {
    return; // .env необязателен — переменные могут прийти из окружения
  }
  for (const line of raw.split('\n')) {
    const m = line.match(/^\s*([A-Z_]+)\s*=\s*(.*)\s*$/);
    if (m && !process.env[m[1]]) process.env[m[1]] = m[2];
  }
}

loadEnv();

export const config = {
  baseURL: process.env.BASE_URL ?? 'http://127.0.0.1:1234/v1',
  apiKey: process.env.API_KEY ?? 'lm-studio',
  model: process.env.MODEL ?? 'gemma-4-e4b-it',
};

setDefaultOpenAIClient(new OpenAI({ baseURL: config.baseURL, apiKey: config.apiKey }));
// LM Studio и OpenRouter дают chat-completions-эндпоинт; Responses — только у самого OpenAI.
setOpenAIAPI('chat_completions');
setTracingDisabled(true);
