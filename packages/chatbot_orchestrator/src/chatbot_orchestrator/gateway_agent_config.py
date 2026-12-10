import re
import tomllib
from hashlib import sha256
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator


class FixtureDocument(BaseModel):
    """Source and content of a document supplied by the offline retrieval fixture."""

    model_config = ConfigDict(extra="forbid")
    source: str = Field(min_length=1, max_length=256)
    text: str = Field(min_length=1, max_length=4096)


class FixtureRetrievalSettings(BaseModel):
    """Bound the number of fixture documents exposed to a single turn."""

    model_config = ConfigDict(extra="forbid")
    documents: list[FixtureDocument] = Field(default_factory=list, max_length=8)


class GatewayAgentSettings(BaseModel):
    """Select the harness model without including credentials in TOML."""

    model_config = ConfigDict(extra="forbid")
    model: Literal["offline", "gemini-3-flash-preview"] = "offline"
    system_prompt: str = Field(
        default="Answer using the retrieval tool.", max_length=4096
    )


class AzureGatewayAgentSettings(BaseModel):
    """Choose an Azure OpenAI v1 deployment or the Foundry Auto router."""

    model_config = ConfigDict(extra="forbid")
    provider: Literal["azure"]
    model: str = Field(pattern=r"^[A-Za-z0-9][A-Za-z0-9_.-]{0,127}$")
    base_url: str
    system_prompt: str = Field(
        default="Answer briefly in plain text.", max_length=4096
    )

    @field_validator("base_url")
    @classmethod
    def validate_azure_base_url(cls, value: str) -> str:
        """Only send the Azure credential to an HTTPS Azure resource endpoint."""
        if not re.fullmatch(
            r"https://[a-z0-9][a-z0-9-]*\.(?:openai\.azure\.com|services\.ai\.azure\.com)/openai/v1/?",
            value,
        ):
            raise ValueError("Azure base URL must be an HTTPS resource endpoint ending in /openai/v1/")
        return value.rstrip("/") + "/"


class GatewayHarnessSettings(BaseModel):
    """Load gateway settings while allowing the legacy [chatbot] table in the same TOML file."""

    harness: GatewayAgentSettings | AzureGatewayAgentSettings
    retrieval: FixtureRetrievalSettings = Field(
        default_factory=FixtureRetrievalSettings
    )

    @classmethod
    def from_toml(
        cls, path: Path, expected_revision: str | None = None
    ) -> "GatewayHarnessSettings":
        """Validate the operator's TOML file against the gateway's startup revision."""
        with path.open("rb") as config:
            contents = config.read(128 * 1024 + 1)
        if len(contents) > 128 * 1024:
            raise ValueError("Gateway TOML exceeds 128 KiB")
        if (
            expected_revision is not None
            and expected_revision != f"sha256:{sha256(contents).hexdigest()}"
        ):
            raise ValueError("Gateway TOML changed since startup")
        return cls.model_validate(tomllib.loads(contents.decode("utf-8")))
