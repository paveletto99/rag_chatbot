from collections.abc import Sequence

from langchain.agents import create_agent
from langchain_core.documents import Document
from langchain_core.language_models import BaseChatModel
from langchain_core.messages import AIMessage, BaseMessage, ToolMessage
from langchain_core.outputs import ChatGeneration, ChatResult
from langchain_core.tools import tool

from .nodes.retrieval import DocumentRetriever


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
                        "id": "offline-retrieval-1",
                        "name": "retrieve_documents",
                        "args": {"query": last_message.text},
                    }
                ],
            )
        return ChatResult(generations=[ChatGeneration(message=reply)])


async def run_gateway_agent(
    prompt: str,
    model: BaseChatModel,
    system_prompt: str,
    retriever: DocumentRetriever | None = None,
) -> str:
    """Run one stateless LangGraph turn and return the final assistant text."""

    tools = []
    if retriever is not None:

        @tool
        async def retrieve_documents(query: str) -> str:
            """Retrieve source excerpts for the question."""
            documents: list[Document] = await retriever(query)
            excerpts = [
                f"[{document.metadata['source']}] {document.page_content}"
                for document in documents
            ]
            return "\n".join(excerpts) or "No fixture documents found."

        tools.append(retrieve_documents)
    agent = create_agent(model, tools, system_prompt=system_prompt)
    result = await agent.ainvoke(
        {"messages": [{"role": "user", "content": prompt}]},
        config={"recursion_limit": 8},
    )
    return result["messages"][-1].text
