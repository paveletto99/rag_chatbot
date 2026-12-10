from chatbot_orchestrator import ChatService
from chatbot_orchestrator.llms.llm_factory import LLMFactory
from chatbot_orchestrator.persistence.saver_factory import get_checkpointer
from chatbot_orchestrator.persistence.store_factory import get_store

from .config import ApiSettings, ChatbotSettings


async def build_chat_service(
    chatbot_settings: ChatbotSettings, api_settings: ApiSettings
) -> ChatService:
    llm_config = chatbot_settings.llm_config
    model_options = {}
    if llm_config.provider == "openai" and llm_config.use_responses_api:
        model_options = {
            "use_responses_api": True,
            "reasoning": llm_config.reasoning,
            "output_version": llm_config.output_version,
        }
    llm = LLMFactory.create(
        llm_config.model_name,
        llm_config.provider,
        llm_config.temperature,
        **model_options,
    )
    checkpointer = await get_checkpointer(
        chatbot_settings.SAVER_BACKEND, api_settings.get_db_uri()
    )
    store = await get_store(chatbot_settings.STORER_BACKEND, api_settings.get_db_uri())
    service = ChatService(llm=llm, checkpointer=checkpointer, store=store)
    await service.compile()
    return service
