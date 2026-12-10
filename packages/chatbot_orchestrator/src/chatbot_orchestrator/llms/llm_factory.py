from langchain.chat_models import init_chat_model
from langchain_core.language_models import BaseChatModel


class LLMFactory:
    @staticmethod
    def create(
        model_name: str, provider: str, temperature: float, **model_options
    ) -> BaseChatModel:
        """Create the configured chat model without binding retrieval tools."""
        return init_chat_model(
            model=model_name,
            model_provider=provider,
            temperature=temperature,
            **model_options,
        )
