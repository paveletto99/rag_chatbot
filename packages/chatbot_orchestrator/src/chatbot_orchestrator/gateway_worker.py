import argparse
import asyncio
import json
import os
import sys
from pathlib import Path
from threading import Thread
from typing import Literal

from pydantic import BaseModel, ConfigDict, SecretStr, field_validator

from .gateway_agent_config import AzureGatewayAgentSettings, GatewayHarnessSettings

FRAME_LIMIT = 128 * 1024
TEXT_LIMIT = 16 * 1024
API_KEY_LIMIT = 4096


class GatewayWorkerRequest(BaseModel):
    """The versioned single-turn request read from the gateway's stdin pipe."""

    model_config = ConfigDict(extra="forbid", strict=True)
    version: Literal[1]
    prompt: str

    @field_validator("prompt")
    @classmethod
    def validate_prompt(cls, prompt: str) -> str:
        """Bound UTF-8 prompt bytes and reject blank messages."""
        if not prompt.strip() or len(prompt.encode("utf-8")) > TEXT_LIMIT:
            raise ValueError("Gateway prompt must contain 1 to 16384 UTF-8 bytes")
        return prompt


def _watch_gateway_pipe() -> None:
    # The gateway keeps stdin open for the life of the worker. EOF means it went away.
    sys.stdin.buffer.read(1)
    os._exit(1)


async def _run_fixture_turn(prompt: str, settings: GatewayHarnessSettings) -> str:
    from langchain_core.documents import Document

    from .gateway_agent import OfflineRetrievalModel, run_gateway_agent

    async def retrieve_fixture_documents(query: str) -> list[Document]:
        return [
            Document(page_content=entry.text, metadata={"source": entry.source})
            for entry in settings.retrieval.documents
        ]

    return await run_gateway_agent(
        prompt,
        OfflineRetrievalModel(),
        settings.harness.system_prompt,
        retriever=retrieve_fixture_documents,
    )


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


async def _run_gemini_turn(
    prompt: str, settings: GatewayHarnessSettings, api_key: SecretStr
) -> str:
    from langchain_google_genai import ChatGoogleGenerativeAI

    from .gateway_agent import run_gateway_agent

    model = ChatGoogleGenerativeAI(
        model=settings.harness.model,
        api_key=api_key,
        vertexai=False,
        thinking_level="minimal",
        max_tokens=256,
        max_retries=0,
        timeout=20,
    )
    return await run_gateway_agent(prompt, model, settings.harness.system_prompt)


async def _run_azure_turn(
    prompt: str, settings: AzureGatewayAgentSettings, api_key: SecretStr
) -> str:
    from langchain_openai import ChatOpenAI

    from .gateway_agent import run_gateway_agent

    model = ChatOpenAI(
        model=settings.model,
        base_url=settings.base_url,
        api_key=api_key,
        use_responses_api=False,
        max_retries=0,
        timeout=25,
    )
    return await run_gateway_agent(prompt, model, settings.system_prompt)


def _worker_error(code: str) -> int:
    print(json.dumps({"version": 1, "error": {"code": code}}), flush=True)
    return 1


def main() -> int:
    """Serve exactly one gateway request over stdio."""
    parser = argparse.ArgumentParser(description="Run one gateway agent turn")
    parser.add_argument("--config", required=True, type=Path)
    parser.add_argument("--config-sha256")
    key_group = parser.add_mutually_exclusive_group()
    key_group.add_argument("--api-key-fd", type=int, choices=[3])
    key_group.add_argument("--gemini-key-fd", type=int, choices=[3])
    args = parser.parse_args()
    try:
        frame = sys.stdin.buffer.readline(FRAME_LIMIT + 1)
        if not frame.endswith(b"\n") or len(frame) > FRAME_LIMIT:
            return _worker_error("INVALID_PARAMS")
        request = GatewayWorkerRequest.model_validate_json(frame)
        settings = GatewayHarnessSettings.from_toml(args.config, args.config_sha256)
        azure = isinstance(settings.harness, AzureGatewayAgentSettings)
        key_fd = args.api_key_fd if azure else args.api_key_fd or args.gemini_key_fd
        api_key = None
        if not azure and settings.harness.model == "offline":
            if key_fd is not None:
                os.close(key_fd)
        elif key_fd is not None:
            api_key = _read_provider_api_key(key_fd)
        else:
            return _worker_error("INVALID_PARAMS")
    except (OSError, ValueError):
        return _worker_error("INVALID_PARAMS")

    Thread(target=_watch_gateway_pipe, daemon=True).start()
    try:
        if api_key is None:
            turn = _run_fixture_turn(request.prompt, settings)
        elif isinstance(settings.harness, AzureGatewayAgentSettings):
            turn = _run_azure_turn(request.prompt, settings.harness, api_key)
        else:
            turn = _run_gemini_turn(request.prompt, settings, api_key)
        text = asyncio.run(turn)
        if not text:
            return _worker_error("HARNESS_FAILED")
        if len(text.encode("utf-8")) > TEXT_LIMIT:
            return _worker_error("RESOURCE_EXHAUSTED")
        reply = json.dumps({"version": 1, "text": text}, ensure_ascii=False)
        print(reply, flush=True)
        return 0
    except Exception:  # noqa: BLE001 - Keep agent failures inside the worker protocol.
        return _worker_error("HARNESS_FAILED")


if __name__ == "__main__":
    # Exit directly after flushing stdout so the stdin watcher cannot delay interpreter teardown.
    os._exit(main())
