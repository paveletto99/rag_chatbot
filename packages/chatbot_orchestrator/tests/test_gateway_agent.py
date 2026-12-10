import asyncio
import json
import sys
from pathlib import Path

import pytest
from chatbot_orchestrator.gateway_agent import GatewayAgent
from langchain_core.language_models.fake_chat_models import FakeMessagesListChatModel
from langchain_core.messages import AIMessage, HumanMessage


class ConversationTestModel(FakeMessagesListChatModel):
    """Report exactly the user messages supplied by the gateway agent."""

    def _generate(self, messages, *args, **kwargs):
        self.responses = [
            AIMessage(
                content=" | ".join(
                    message.text
                    for message in messages
                    if isinstance(message, HumanMessage)
                )
            )
        ]
        return super()._generate(messages, *args, **kwargs)


@pytest.mark.asyncio
async def test_gateway_agent_reuses_history_only_within_the_same_thread():
    agent = GatewayAgent(ConversationTestModel(responses=[]), "Be brief.")

    assert await agent.answer("My name is Alex.", "first") == "My name is Alex."
    assert await agent.answer("Who am I?", "second") == "Who am I?"
    assert await agent.answer("Who am I?", "first") == "My name is Alex. | Who am I?"


@pytest.mark.asyncio
async def test_gateway_worker_keeps_accepting_turns_after_an_invalid_frame():
    config = Path(__file__).resolve().parents[1] / "gateway.example.toml"
    worker = await asyncio.create_subprocess_exec(
        sys.executable,
        "-I",
        "-m",
        "chatbot_orchestrator.gateway_worker",
        "--persistent",
        "--config",
        str(config),
        stdin=asyncio.subprocess.PIPE,
        stdout=asyncio.subprocess.PIPE,
    )
    assert worker.stdin is not None and worker.stdout is not None
    try:

        async def send(frame):
            worker.stdin.write(frame + b"\n")
            await worker.stdin.drain()
            return json.loads(await asyncio.wait_for(worker.stdout.readline(), 10))

        for prompt in ["First question", "Second question"]:
            reply = await send(
                json.dumps(
                    {"version": 1, "prompt": prompt, "thread_id": "same-chat"}
                ).encode()
            )
            assert reply["version"] == 1
            assert "The checkout desk opens at 9 AM." in reply["text"]
            assert await send(b"{}") == {
                "version": 1,
                "error": {"code": "INVALID_PARAMS"},
            }
    finally:
        worker.stdin.close()
        await asyncio.wait_for(worker.wait(), 10)
