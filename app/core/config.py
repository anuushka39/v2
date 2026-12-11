from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")
    DB_URL: str
    GEMINI_API_KEY: str
    ENCRYPTION_KEY: str
    TELEGRAM_BOT_TOKEN: str
    TELEGRAM_WEBHOOK_SECRET: str
settings = Settings()

#1. Webhook authentication: Anyone who discovers your endpoint URL could otherwise send fake Telegram updates. We'll use Telegram's secret_token and validate the X-Telegram-Bot-Api-Secret-Token header.
#2. Duplicate update prevention: Telegram can retry webhook deliveries. We should prevent the same message from being processed twice using update_id.
