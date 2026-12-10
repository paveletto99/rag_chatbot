from dataclasses import asdict, dataclass
from typing import Any


@dataclass
class LLMConfig:
    """Configuration for LLM instantiation"""

    # Core LLM parameters
    model_name: str
    provider: str
    temperature: float

    # OpenAI Responses API specific
    use_responses_api: bool = False
    reasoning: dict[str, str] = None
    output_version: str = "v1"

    # Optional general parameters
    max_tokens: int | None = None
    top_p: float | None = None
    frequency_penalty: float | None = None

    def __post_init__(self):
        """Initialize defaults for mutable fields"""
        if self.reasoning is None:
            self.reasoning = {"effort": "low"}

    def to_factory_kwargs(self) -> dict[str, Any]:
        """Return the serialized chat model settings."""
        return asdict(self)

    def __repr__(self) -> str:
        """Pretty print for debugging"""
        return (
            f"LLMConfig(model={self.model_name}, provider={self.provider}, "
            f"temp={self.temperature}, responses_api={self.use_responses_api})"
        )
