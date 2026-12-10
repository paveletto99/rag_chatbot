import pytest
from api import app, wiring
from fastapi.testclient import TestClient
from langchain_core.documents import Document
from langchain_core.language_models.fake_chat_models import FakeListChatModel


class ChatEndpointVectorStore:
    """Record the questions the API passes to its injected vector store."""

    def __init__(self):
        self.queries: list[str] = []

    async def asimilarity_search(self, query: str) -> list[Document]:
        self.queries.append(query)
        return [Document(page_content="The library opens at 9 AM.")]


@pytest.fixture(scope="module")
def vector_store():
    return ChatEndpointVectorStore()


@pytest.fixture(scope="module")
def client(vector_store):
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(wiring, "get_vector_store", lambda settings: vector_store)
        patch.setattr(wiring.LLMFactory, "create", lambda *args: FakeListChatModel(responses=["The library opens at 9 AM."]))
        with TestClient(app) as test_client:
            yield test_client


class TestChatEndpoint:
    """Test the /chat endpoint."""
    
    def test_chat_success(self, client, vector_store):
        """Test successful chat request."""
        response = client.post(
            "/chat",
            json={"message": "Hello", "thread_id": "test-123"}
        )
        assert response.status_code == 200
        assert response.json()["response"] == "The library opens at 9 AM."
        assert vector_store.queries == ["Hello"]
    
    def test_chat_missing_message(self, client):
        """Test chat with missing required field."""
        response = client.post(
            "/chat",
            json={"thread_id": "test-123"}
        )
        assert response.status_code == 422  # Validation error
    
    def test_chat_empty_message(self, client):
        """Test chat with empty message."""
        response = client.post(
            "/chat",
            json={"message": "", "thread_id": "test-123"}
        )
        assert response.status_code == 422 

class TestLivenessEndpoint:
    """Test the /liveness endpoint."""
    
    def test_liveness_up(self, client):
        """Test that liveness endpoint returns healthy status."""
        response = client.get("/liveness")
        assert response.status_code == 200
        assert response.json() == {"message": "OK"}  # Adjust to your response
    
    def test_liveness_response_structure(self, client):
        """Test liveness response has expected structure."""
        response = client.get("/liveness")
        data = response.json()
        assert "message" in data
