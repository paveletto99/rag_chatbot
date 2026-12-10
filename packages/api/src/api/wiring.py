from chatbot_orchestrator import ChatService
from chatbot_orchestrator.graphs.registry import get_graph_builder
from chatbot_orchestrator.llms.llm_factory import LLMFactory
from chatbot_orchestrator.persistence.saver_factory import get_checkpointer
from chatbot_orchestrator.persistence.store_factory import get_store
from core import get_vector_store
from langchain_openai import ChatOpenAI

from .config import ApiSettings, ChatbotSettings, CoreSettings


async def build_chat_service(
    core_settings: CoreSettings,
    chatbot_settings: ChatbotSettings,
    api_settings: ApiSettings,
) -> ChatService:
    llm_config = chatbot_settings.llm_config
    if llm_config.provider == "openai" and llm_config.use_responses_api:
        llm = ChatOpenAI(
            model=llm_config.model_name,
            use_responses_api=True,
            reasoning=llm_config.reasoning,
            output_version="v1",
        ).bind_tools(
            [{"type": "file_search", "vector_store_ids": llm_config.vector_store_ids}]
        )
    else:
        llm = LLMFactory.create(
            llm_config.model_name, llm_config.provider, llm_config.temperature
        )
    vector_store = get_vector_store(core_settings)
    retriever = vector_store.asimilarity_search if vector_store is not None else None
    checkpointer = await get_checkpointer(
        chatbot_settings.SAVER_BACKEND, api_settings.get_db_uri()
    )
    store = await get_store(chatbot_settings.STORER_BACKEND, api_settings.get_db_uri())
    service = ChatService(
        graph_builder=get_graph_builder(chatbot_settings.GRAPH_NAME),
        llm=llm,
        retriever=retriever,
        checkpointer=checkpointer,
        store=store,
        university=chatbot_settings.UNIVERSITY,
    )

    await service.compile()

    return service
