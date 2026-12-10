from __future__ import annotations

from langchain_core.language_models import BaseChatModel
from chatbot_orchestrator.nodes.retrieval import DocumentRetriever, build_retrieval_node
from langgraph.graph import StateGraph, START, END

from chatbot_orchestrator.graphs.base import GraphBuilder
from chatbot_orchestrator.schemas.schemas import RagState
from chatbot_orchestrator.nodes.generation import build_single_rag_node

from chatbot_orchestrator.prompts.rag import get_rag_prompt


class RAGGraphBuilder(GraphBuilder):
    """
    Configurable RAG graph.

    Defaults are sensible, but every dependency can be overridden:

        # Default
        RAGGraph()

        # Everything custom
        RAGGraph(
            retriever=my_retriever,
            llm=my_llm,
        )
    """

    def __init__(
        self,
        retriever: DocumentRetriever | None = None,
        llm: BaseChatModel | None = None,
    ):
        super().__init__(retriever, llm)


    @property
    def name(self) -> str:
        return "BasicRagGraph"

    def build(self) -> StateGraph:
        # ── Create node functions via factories ─────────
        retrieve = build_retrieval_node(retriever=self._retriever)
        generate = build_single_rag_node(
            llm=self._llm,
            prompt=get_rag_prompt(),
        )

        # ── Assemble graph ──────────────────────────────
        builder = StateGraph(RagState)

        builder.add_node("retrieve", retrieve)
        builder.add_node("generate", generate)

        builder.add_edge(START, "retrieve")
        builder.add_edge("retrieve", "generate")
        builder.add_edge("generate", END)

        return builder