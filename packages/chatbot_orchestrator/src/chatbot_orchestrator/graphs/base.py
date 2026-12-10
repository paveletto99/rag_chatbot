from langchain_core.language_models import BaseChatModel
from langchain_core.messages import SystemMessage
from langgraph.graph import END, START, MessagesState, StateGraph

from ..prompts.mock import MOCK_SYSTEM_PROMPT


class BaseGraphBuilder:
    """Build the single chat graph with a placeholder system prompt."""

    def __init__(self, llm: BaseChatModel):
        self._llm = llm

    def build(self) -> StateGraph:
        async def answer(state: MessagesState):
            messages = [SystemMessage(content=MOCK_SYSTEM_PROMPT), *state["messages"]]
            return {"messages": [await self._llm.ainvoke(messages)]}

        graph = StateGraph(MessagesState)
        graph.add_node("answer", answer)
        graph.add_edge(START, "answer")
        graph.add_edge("answer", END)
        return graph
