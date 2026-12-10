import json
from typing import Any

import litellm
from litellm.exceptions import (
    APIConnectionError,
    APIError,
    AuthenticationError,
    BadRequestError,
    RateLimitError,
    Timeout,
)

from errors import (
    LiteLLMCallError,
    LiteLLMConfigError,
    LiteLLMExternalError,
    LiteLLMTimeoutError,
)
from llm_api_caller import Base_api_caller, CallResult, register


@register("litellm")
class LiteLLM_Plugin(Base_api_caller):
    def call_api(
        self, prompt: str, response_schema: dict[str, Any] | None = None
    ) -> CallResult:  # call API via LiteLLM

        # define output format
        response_format = None
        if response_schema is not None:
            response_format = {
                "type": "json_schema",
                "json_schema": {
                    "name": "schema_extraction",
                    "schema": response_schema,
                },
            }
        try:
            response = litellm.completion(
                model=f"{self.provider}/{self.model}",
                api_base=self.base_url,
                api_key=self.api_key,
                messages=[{"role": "user", "content": prompt}],
                temperature=self.temperature,
                max_tokens=self.max_tokens,
                top_p=self.top_p,
                timeout=self.timeout,
                stream=True,
                num_retries=self.max_retries,
                stream_options={"include_usage": True},
                response_format=response_format,
                **self.extra_params,
            )
            content_parts: list[str] = []
            reasoning_parts: list[str] = []
            usage = None

            for chunk in response:
                if chunk.choices:
                    delta = chunk.choices[0].delta
                    if getattr(delta, "content", None):
                        content_parts.append(delta.content)
                    if getattr(delta, "reasoning_content", None):
                        reasoning_parts.append(delta.reasoning_content)
                if getattr(chunk, "usage", None):
                    usage = chunk.usage
            content = "".join(content_parts)
            reasoning = "".join(reasoning_parts) or None

            try:
                answer = json.loads(content)
            except json.JSONDecodeError:
                answer = content

            return {
                "answer": answer,
                "reasoning": reasoning,
                "max_tokens": self.max_tokens,
                "prompt_tokens": getattr(usage, "prompt_tokens", None),
                "completion_tokens": getattr(usage, "completion_tokens", None),
                "total_tokens": getattr(usage, "total_tokens", None),
            }
        except (Timeout, TimeoutError):
            raise LiteLLMTimeoutError(
                f"LLM request timed out after {self.timeout} seconds."
            ) from None

        except AuthenticationError:
            raise LiteLLMConfigError(
                "LLM authentication failed. Check your API key."
            ) from None

        except BadRequestError as e:
            raise LiteLLMConfigError(
                f"Invalid LLM request or configuration: {e}"
            ) from None

        except RateLimitError:
            raise LiteLLMExternalError("LLM provider rate limit exceeded.") from None

        except APIConnectionError:
            raise LiteLLMExternalError(
                "Could not connect to the LLM provider."
            ) from None

        except APIError:
            raise LiteLLMExternalError(
                "The LLM provider returned an API error."
            ) from None

        except Exception:
            raise LiteLLMCallError(
                "An unexpected error occurred during the LLM call."
            ) from None
