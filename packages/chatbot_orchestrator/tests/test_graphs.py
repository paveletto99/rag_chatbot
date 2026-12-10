import pytest
from chatbot_orchestrator import ChatService
from langchain_core.language_models.fake_chat_models import FakeListChatModel
from langgraph.checkpoint.memory import InMemorySaver


@pytest.mark.asyncio
async def test_base_graph_answers_chat_requests():
    service = ChatService(
        llm=FakeListChatModel(responses=["First answer", "Second answer"]),
        checkpointer=InMemorySaver(),
    )
    await service.compile()

    assert await service.ainvoke("First question", "chat") == "First answer"
    assert await service.ainvoke("Second question", "chat") == "Second answer"
