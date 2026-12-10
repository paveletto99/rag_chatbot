from langchain_core.language_models import BaseChatModel

from .graphs.base import BaseGraphBuilder


class ChatService:
    """Compile the API's base graph once and invoke it for a chat thread."""

    def __init__(self, llm: BaseChatModel, checkpointer=None, store=None):
        self.llm = llm
        self.checkpointer = checkpointer
        self.store = store
        self._compiled_graph = None

    async def compile(self):
        self._compiled_graph = (
            BaseGraphBuilder(self.llm)
            .build()
            .compile(checkpointer=self.checkpointer, store=self.store)
        )

    async def ainvoke(self, message: str, thread_id: str) -> str:
        if self._compiled_graph is None:
            raise RuntimeError("Graph not compiled")

        result = await self._compiled_graph.ainvoke(
            {"messages": [{"role": "user", "content": message}]},
            config={"configurable": {"thread_id": thread_id}},
        )
        return result["messages"][-1].text
