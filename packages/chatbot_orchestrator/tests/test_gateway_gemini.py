import json
import socket
from pathlib import Path

import httpx
import pytest
from chatbot_orchestrator.gateway_agent_config import GatewayHarnessSettings
from chatbot_orchestrator.gateway_worker import _build_gateway_agent
from google.genai import _api_client
from pydantic import SecretStr


@pytest.mark.asyncio
async def test_gateway_agent_sends_one_plain_text_request_to_gemini(monkeypatch):
    settings = GatewayHarnessSettings.from_toml(
        Path(__file__).resolve().parents[1] / "gateway.gemini.toml"
    )
    prompt = "What is a rainbow? Answer in one sentence."
    answer = "A rainbow is an arc of colors formed when sunlight passes through water droplets."
    requests = []

    async def reply_to_gemini_request(client, request, **kwargs):
        requests.append(request)
        assert request.url.host == "generativelanguage.googleapis.com"
        assert request.url.path.endswith("/gemini-3-flash-preview:generateContent")
        payload = json.loads(await request.aread())
        assert payload["contents"][0]["parts"][0]["text"] == prompt
        assert not payload.get("tools")
        return httpx.Response(
            200,
            json={
                "candidates": [
                    {
                        "content": {"role": "model", "parts": [{"text": answer}]},
                        "finishReason": "STOP",
                    }
                ]
            },
            request=request,
        )

    def reject_network(*args, **kwargs):
        raise AssertionError("Gemini request escaped the test transport")

    monkeypatch.setattr(socket, "getaddrinfo", reject_network)
    monkeypatch.setattr(_api_client, "has_aiohttp", False)
    monkeypatch.setattr(httpx.AsyncClient, "send", reply_to_gemini_request)

    assert (
        await _build_gateway_agent(settings, SecretStr("synthetic-test-key")).answer(
            prompt, "test"
        )
        == answer
    )
    assert len(requests) == 1
