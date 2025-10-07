from pydantic_settings import BaseSettings
from typing import Optional


class Settings(BaseSettings):
    """
    Application configuration settings.
    Automatically loads values from a .env file or environment variables.
    """

    # 🔹 Groq Configuration
    groq_api_key: Optional[str] = None
    groq_model: Optional[str] = None

    # 🔹 Notion MCP Configuration
    notion_mcp_token: Optional[str] = None
    notion_mcp_server_url: Optional[str] = "https://api.notion.com/v1"

    # 🔹 Application Settings
    log_level: Optional[str] = None
    max_retries: Optional[int] = 3
    timeout: Optional[int] = None

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = False


# ✅ Initialize global settings instance
settings = Settings()
