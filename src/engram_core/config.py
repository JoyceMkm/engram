from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    engram_host: str = "127.0.0.1"
    engram_port: int = 8765
    engram_db_path: Path = Path("./data/engram.db")
    engram_api_token: str = ""

    engram_llm_base_url: str = "https://api.openai.com/v1"
    engram_llm_api_key: str = ""
    engram_chat_model: str = "gpt-4.1-mini"
    engram_extract_model: str = "gpt-4.1-mini"
    engram_embedding_model: str = "text-embedding-3-small"

    @property
    def llm_configured(self) -> bool:
        return bool(self.engram_llm_api_key and self.engram_llm_api_key != "sk-replace-me")


settings = Settings()
