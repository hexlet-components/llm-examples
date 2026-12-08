"""Config внешнего LLM-provider через .env (pydantic-settings).

Поля читаются из LLM_API_KEY / LLM_MODEL / LLM_BASE_URL (env_prefix="LLM_").
api_key без default: нет ключа — ValidationError при импорте, а не посреди запроса.
Шаблон — ../practice.md §7 и ../example/env_config.py.
"""
from pydantic_settings import BaseSettings, SettingsConfigDict

# TODO: class ExternalLLMSettings(BaseSettings) с api_key / model / base_url

settings = None  # TODO: заменить на instance настроек
