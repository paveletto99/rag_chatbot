from collections.abc import Awaitable, Callable

from langchain_core.documents import Document

# Retrieve documents from an injected backend, preserving their source metadata.
DocumentRetriever = Callable[[str], Awaitable[list[Document]]]


def build_retrieval_node(retriever: DocumentRetriever | None):
    """Build an async graph node using the retrieval interface."""
    if retriever is None:
        raise ValueError("This chatbot graph requires a document retriever")

    async def retrieve(state):
        question = state["messages"][-1].content
        return {"documents": await retriever(question)}

    return retrieve
