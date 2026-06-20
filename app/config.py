"""Environment-backed configuration for the Camp Concierge service."""
from __future__ import annotations

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env", env_file_encoding="utf-8", extra="ignore"
    )

    # Nebius Token Factory (OpenAI-compatible) — powers the Camp Advisor call.
    nebius_api_key: str = ""
    nebius_base_url: str = "https://api.studio.nebius.com/v1"
    nebius_model: str = "meta-llama/Llama-3.3-70B-Instruct"

    # Resend — registration email.
    resend_api_key: str = ""
    email_from: str = "Camp Concierge <onboarding@resend.dev>"
    registration_email_to: str = "shweta.webapp@gmail.com"

    # ElevenLabs ConvAI — voice widget.
    elevenlabs_agent_id: str = ""

    # Shared secret ElevenLabs sends as "Authorization: Bearer <key>".
    # Empty string disables the check (open endpoint — dev only).
    custom_llm_api_key: str = ""

    # Server.
    host: str = "0.0.0.0"
    port: int = 8000


settings = Settings()
