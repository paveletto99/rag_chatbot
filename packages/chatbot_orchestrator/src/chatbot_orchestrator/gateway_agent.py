from collections.abc import Awaitable, Callable, Sequence
from uuid import uuid4

from langchain.agents import create_agent
from langchain_core.documents import Document
from langchain_core.language_models import BaseChatModel
from langchain_core.messages import AIMessage, BaseMessage, ToolMessage
from langchain_core.outputs import ChatGeneration, ChatResult
from langchain_core.tools import tool
from langgraph.checkpoint.memory import InMemorySaver

DocumentRetriever = Callable[[str], Awaitable[list[Document]]]


class OfflineRetrievalModel(BaseChatModel):
    """Exercise the agent tool loop deterministically without a model provider."""

    @property
    def _llm_type(self) -> str:
        return "offline-retrieval"

    def bind_tools(self, tools: Sequence, **kwargs):
        return self

    def _generate(
        self, messages: list[BaseMessage], stop=None, run_manager=None, **kwargs
    ):
        last_message = messages[-1]
        if isinstance(last_message, ToolMessage):
            reply = AIMessage(content=f"Mock retrieval result\n{last_message.content}")
        else:
            reply = AIMessage(
                content="",
                tool_calls=[
                    {
                        "id": f"offline-retrieval-{uuid4()}",
                        "name": "retrieve_documents",
                        "args": {"query": last_message.text},
                    }
                ],
            )
        return ChatResult(generations=[ChatGeneration(message=reply)])


class GatewayAgent:
    """Keep one compiled agent and isolate conversation memory by thread ID."""

    def __init__(
        self,
        model: BaseChatModel,
        system_prompt: str,
        retriever: DocumentRetriever | None = None,
    ):
        tools = []
        if retriever is not None:

            @tool
            async def retrieve_documents(query: str) -> str:
                """Retrieve source excerpts for the question."""
                documents = await retriever(query)
                excerpts = [
                    f"[{document.metadata['source']}] {document.page_content}"
                    for document in documents
                ]
                return "\n".join(excerpts) or "No fixture documents found."

            tools.append(retrieve_documents)
        self._agent = create_agent(
            model, tools, system_prompt=system_prompt, checkpointer=InMemorySaver()
        )

    async def answer(self, prompt: str, thread_id: str) -> str:
        """Append a user message to a thread and return the assistant's reply."""
        result = await self._agent.ainvoke(
            {"messages": [{"role": "user", "content": prompt}]},
            config={"configurable": {"thread_id": thread_id}, "recursion_limit": 8},
        )
        return result["messages"][-1].text
