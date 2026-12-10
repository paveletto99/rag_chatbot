import pytest
from api import app, wiring
from fastapi.testclient import TestClient
from langchain_core.language_models.fake_chat_models import FakeListChatModel


@pytest.fixture(scope="module")
def client():
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(
            wiring.LLMFactory,
            "create",
            lambda *args: FakeListChatModel(responses=["The library opens at 9 AM."]),
        )
        with TestClient(app) as test_client:
            yield test_client


class TestChatEndpoint:
    """Test the /chat endpoint."""

    def test_chat_success(self, client):
        """Test successful chat request."""
        response = client.post(
            "/chat", json={"message": "Hello", "thread_id": "test-123"}
        )
        assert response.status_code == 200
        assert response.json()["response"] == "The library opens at 9 AM."

    def test_chat_missing_message(self, client):
        """Test chat with missing required field."""
        response = client.post("/chat", json={"thread_id": "test-123"})
        assert response.status_code == 422  # Validation error

    def test_chat_empty_message(self, client):
        """Test chat with empty message."""
        response = client.post("/chat", json={"message": "", "thread_id": "test-123"})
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
