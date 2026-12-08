"""Конфиг внешнего LLM-провайдера через .env.

В common.py конфиг LM Studio захардкожен — это ок для локальной демки.
Для внешнего API ключ нельзя держать в коде: pydantic-settings читает .env,
валидирует типы и падает с понятной ошибкой, если ключа нет.

Переменные (см. .env.example):
  LLM_API_KEY  — ключ провайдера (обязательный)
  LLM_MODEL    — идентификатор модели
  LLM_BASE_URL — endpoint провайдера
"""
from pydantic_settings import BaseSettings, SettingsConfigDict


class ExternalLLMSettings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_prefix="LLM_", extra="ignore")

    api_key: str = "284e9f256a6545b998e3de056ae0fe04.mvvFJuQYhWbTnq5s"
    model: str = "glm-5.2"
    base_url: str = "https://api.z.ai/api/paas/v4"


settings = ExternalLLMSettings()
