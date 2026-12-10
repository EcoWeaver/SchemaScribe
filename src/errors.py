class UserError(Exception):
    """base class for all expected user induced errors
    (mainly used to exit program without printing stacktrace for better readability)"""


class PluginError(UserError):
    """Base class for plugin-related errors."""


class UnknownPluginError(PluginError):
    def __init__(self, name: str, available: list[str]):
        super().__init__(f"Unknown plugin '{name}'. Available: {available}")


# LiteLLM errors
class LiteLLMError(UserError):
    """Base class for all LiteLLM-related errors."""


class LiteLLMConfigError(LiteLLMError):
    """Invalid user-provided LiteLLM configuration."""


class LiteLLMTimeoutError(LiteLLMError):
    """The LLM request timed out."""


class LiteLLMExternalError(LiteLLMError):
    """An external service/provider error occurred."""


class LiteLLMCallError(LiteLLMError):
    """An unexpected error occurred during the LLM call."""
