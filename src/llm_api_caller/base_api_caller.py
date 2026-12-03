from abc import ABC, abstractmethod
from typing import Any, TypedDict

from cli.config import LLMConfig


class CallResult(TypedDict):
    answer: Any
    reasoning: str | None
    max_tokens: int | None
    prompt_tokens: int | None
    completion_tokens: int | None
    total_tokens: int | None


class Base_api_caller(ABC):
    name: str  # Registry-Name

    def __init__(self, config: LLMConfig) -> None:
        self.provider = config.provider
        self.base_url = config.base_url
        self.api_key = config.api_key
        self.model = config.model_name
        self.temperature = config.temperature
        self.max_tokens = config.max_tokens
        self.top_p = config.top_p
        self.timeout = config.timeout_llm
        self.max_retries = config.max_retries
        self.extra_params = config.extra_params

        self.setup()

    def setup(self) -> None:  # noqa: B027
        pass  # if needed

    @abstractmethod
    def call_api(
        self, prompt: str, response_schema: dict[str, Any] | None = None
    ) -> CallResult: ...
