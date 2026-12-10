import argparse
import asyncio
import json
import os
import sys
from pathlib import Path
from threading import Thread
from typing import Literal

from langchain.chat_models import init_chat_model
from langchain_core.documents import Document
from pydantic import BaseModel, ConfigDict, Field, SecretStr, field_validator

from .gateway_agent import GatewayAgent, OfflineRetrievalModel
from .gateway_agent_config import AzureGatewayAgentSettings, GatewayHarnessSettings

FRAME_LIMIT = 128 * 1024
TEXT_LIMIT = 16 * 1024
API_KEY_LIMIT = 4096


class GatewayWorkerRequest(BaseModel):
    """One prompt and its conversation identity in the gateway stdin protocol."""

    model_config = ConfigDict(extra="forbid", strict=True)
    version: Literal[1]
    prompt: str
    thread_id: str = Field(default="default", min_length=1, max_length=256)

    @field_validator("prompt")
    @classmethod
    def validate_prompt(cls, prompt: str) -> str:
        """Bound UTF-8 prompt bytes and reject blank messages."""
        if not prompt.strip() or len(prompt.encode("utf-8")) > TEXT_LIMIT:
            raise ValueError("Gateway prompt must contain 1 to 16384 UTF-8 bytes")
        return prompt


def _read_provider_api_key(key_fd: int) -> SecretStr:
    with os.fdopen(key_fd, "rb") as key_file:
        key_bytes = key_file.read(API_KEY_LIMIT + 1)
    key = key_bytes.strip()
    if (
        len(key_bytes) > API_KEY_LIMIT
        or not key
        or not all(33 <= byte <= 126 for byte in key)
    ):
        raise ValueError("Provider key file must contain one nonempty key")
    return SecretStr(key.decode("ascii"))


def _build_gateway_agent(
    settings: GatewayHarnessSettings, api_key: SecretStr | None
) -> GatewayAgent:
    harness = settings.harness
    if (
        not isinstance(harness, AzureGatewayAgentSettings)
        and harness.model == "offline"
    ):

        async def retrieve_fixture_documents(_query: str) -> list[Document]:
            return [
                Document(page_content=entry.text, metadata={"source": entry.source})
                for entry in settings.retrieval.documents
            ]

        return GatewayAgent(
            OfflineRetrievalModel(), harness.system_prompt, retrieve_fixture_documents
        )

    if api_key is None:
        raise ValueError("The configured gateway model requires an API key descriptor")
    if isinstance(harness, AzureGatewayAgentSettings):
        provider = "openai"
        model_options = {
            "base_url": harness.base_url,
            "use_responses_api": False,
            "timeout": 25,
        }
    else:
        provider = "google_genai"
        model_options = {
            "vertexai": False,
            "thinking_level": "minimal",
            "max_tokens": 256,
            "timeout": 20,
        }
    model = init_chat_model(
        harness.model,
        model_provider=provider,
        api_key=api_key,
        max_retries=0,
        **model_options,
    )
    return GatewayAgent(model, harness.system_prompt)


def _worker_error(code: str) -> int:
    print(json.dumps({"version": 1, "error": {"code": code}}), flush=True)
    return 1


async def _run_turn(agent: GatewayAgent, frame: bytes) -> int:
    """Validate one frame and invoke the existing agent for its thread."""
    try:
        if not frame.endswith(b"\n") or len(frame) > FRAME_LIMIT:
            return _worker_error("INVALID_PARAMS")
        request = GatewayWorkerRequest.model_validate_json(frame)
    except ValueError:
        return _worker_error("INVALID_PARAMS")

    try:
        text = await agent.answer(request.prompt, request.thread_id)
        if not text:
            return _worker_error("HARNESS_FAILED")
        if len(text.encode("utf-8")) > TEXT_LIMIT:
            return _worker_error("RESOURCE_EXHAUSTED")
        print(json.dumps({"version": 1, "text": text}, ensure_ascii=False), flush=True)
        return 0
    except Exception:  # noqa: BLE001 - Keep agent failures inside the worker protocol.
        return _worker_error("HARNESS_FAILED")


def _read_gateway_frames(
    loop: asyncio.AbstractEventLoop, frames: asyncio.Queue[bytes]
) -> None:
    while True:
        frame = sys.stdin.buffer.readline(FRAME_LIMIT + 1)
        if not frame:
            # The gateway keeps the pipe open. Exit promptly even during a provider call.
            os._exit(0)
        asyncio.run_coroutine_threadsafe(frames.put(frame), loop).result()
        if not frame.endswith(b"\n"):
            # A partial or oversized frame cannot be followed by a well-framed request.
            return


async def _serve_gateway_turns(agent: GatewayAgent) -> int:
    frames: asyncio.Queue[bytes] = asyncio.Queue(maxsize=1)
    Thread(
        target=_read_gateway_frames,
        args=(asyncio.get_running_loop(), frames),
        daemon=True,
    ).start()
    while True:
        frame = await frames.get()
        status = await _run_turn(agent, frame)
        if not frame.endswith(b"\n"):
            return status


def _watch_gateway_pipe() -> None:
    sys.stdin.buffer.read(1)
    os._exit(1)


def main() -> int:
    """Build the gateway agent once and serve turns until the gateway closes."""
    parser = argparse.ArgumentParser(description="Run gateway agent turns")
    parser.add_argument("--config", required=True, type=Path)
    parser.add_argument("--config-sha256")
    parser.add_argument("--persistent", action="store_true")
    key_group = parser.add_mutually_exclusive_group()
    key_group.add_argument("--api-key-fd", type=int, choices=[3])
    key_group.add_argument("--gemini-key-fd", type=int, choices=[3])
    args = parser.parse_args()

    try:
        settings = GatewayHarnessSettings.from_toml(args.config, args.config_sha256)
        if (
            isinstance(settings.harness, AzureGatewayAgentSettings)
            and args.gemini_key_fd
        ):
            return _worker_error("INVALID_PARAMS")
        key_fd = args.api_key_fd or args.gemini_key_fd
        api_key = None
        if key_fd is not None:
            if (
                not isinstance(settings.harness, AzureGatewayAgentSettings)
                and settings.harness.model == "offline"
            ):
                os.close(key_fd)
            else:
                api_key = _read_provider_api_key(key_fd)
        agent = _build_gateway_agent(settings, api_key)
    except (OSError, ValueError):
        return _worker_error("INVALID_PARAMS")
    except Exception:  # noqa: BLE001 - Keep provider startup failures inside the protocol.
        return _worker_error("HARNESS_FAILED")

    if args.persistent:
        return asyncio.run(_serve_gateway_turns(agent))
    frame = sys.stdin.buffer.readline(FRAME_LIMIT + 1)
    Thread(target=_watch_gateway_pipe, daemon=True).start()
    return asyncio.run(_run_turn(agent, frame))


if __name__ == "__main__":
    os._exit(main())
