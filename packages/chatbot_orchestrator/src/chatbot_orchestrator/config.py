import os
import tomllib
from pathlib import Path
from typing import Optional

from pydantic import Field, computed_field
from pydantic_settings import BaseSettings, SettingsConfigDict

from .llms.config import LLMConfig

class ChatbotSettings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="CHATBOT_",
        extra="ignore",
    )

    # Graph & LLM Selection
    GRAPH_NAME: str
    MODEL_NAME: str
    PROVIDER_NAME: str
    MODEL_TEMPERATURE: float
    
    # OpenAI Responses API (special case)
    USE_RESPONSES_API: bool = Field(default=False)
    OPENAI_RESPONSES_VS_ID: str = Field(default="")
    OPENAI_REASONING_EFFORT: str = Field(default="low")
    OPENAI_OUTPUT_VERSION: str = Field(default="v1")
    
    # Additional LLM parameters
    MODEL_MAX_TOKENS: Optional[int] = Field(default=None)
    MODEL_TOP_P: Optional[float] = Field(default=None)
    MODEL_FREQUENCY_PENALTY: Optional[float] = Field(default=None)

    # Short and long term memory configuration
    SAVER_BACKEND: str
    STORER_BACKEND: str

    # University name
    UNIVERSITY: str

    @classmethod
    def settings_customise_sources(
        cls,
        settings_cls,
        init_settings,
        env_settings,
        dotenv_settings,
        file_secret_settings,
    ):
        """Keep existing CHATBOT_* variables ahead of optional TOML settings."""
        return (
            init_settings,
            env_settings,
            dotenv_settings,
            file_secret_settings,
            cls._toml_settings,
        )

    @staticmethod
    def _toml_settings():
        if path := os.environ.get("CHATBOT_CONFIG_FILE"):
            with Path(path).open("rb") as config:
                settings = tomllib.load(config).get("chatbot", {})
            if not isinstance(settings, dict):
                raise ValueError("Chatbot TOML settings must be a [chatbot] table")
            return {key.upper(): value for key, value in settings.items()}
        return {}

    @computed_field
    @property
    def llm_config(self) -> LLMConfig:
        """
        Build LLMConfig from the chatbot settings.
        This is the source of truth for LLM instantiation.
        """
        return LLMConfig(
            model_name=self.MODEL_NAME,
            provider=self.PROVIDER_NAME,
            temperature=self.MODEL_TEMPERATURE,
            use_responses_api=self.USE_RESPONSES_API,
            vector_store_ids=[self.OPENAI_RESPONSES_VS_ID] if self.OPENAI_RESPONSES_VS_ID else [],
            reasoning={"effort": self.OPENAI_REASONING_EFFORT},
            output_version=self.OPENAI_OUTPUT_VERSION,
            max_tokens=self.MODEL_MAX_TOKENS,
            top_p=self.MODEL_TOP_P,
            frequency_penalty=self.MODEL_FREQUENCY_PENALTY,
        )
