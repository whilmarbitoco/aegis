"""Runtime configuration for AEGIS."""
from __future__ import annotations

import os
from dataclasses import dataclass


@dataclass
class Config:
    dcma_url: str = "http://localhost:3030"
    use_stub_dcma: bool = False
    host: str = "0.0.0.0"
    port: int = 8080
    llm_model: str | None = None
    llm_api_key: str | None = None
    telegram_bot_token: str | None = None
    telegram_chat_id: str = "8746597714"
    console_html: str = ""

    @classmethod
    def load(cls) -> "Config":
        from dotenv import load_dotenv
        load_dotenv()
        return cls(
            dcma_url=os.getenv("DCMA_URL", "http://localhost:3030"),
            use_stub_dcma=os.getenv("USE_STUB_DCMA", "false").lower() == "true",
            host=os.getenv("AEGIS_HOST", "0.0.0.0"),
            port=int(os.getenv("AEGIS_PORT", "8080")),
            llm_model=os.getenv("AEGIS_LLM_MODEL") or None,
            llm_api_key=os.getenv("AEGIS_LLM_API_KEY") or None,
            telegram_bot_token=os.getenv("TELEGRAM_BOT_TOKEN") or None,
            telegram_chat_id=os.getenv("TELEGRAM_CHAT_ID", "8746597714"),
            console_html=os.getenv("CONSOLE_HTML", ""),
        )
