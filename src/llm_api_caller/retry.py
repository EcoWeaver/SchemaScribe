from pathlib import Path

from llm_api_caller.base_api_caller import Base_api_caller, CallResult
from prompt.prompt_fusion import prompt_fusion
from validator.schema import ValidationResult, validate_answer


def call_retry(
    api_caller: Base_api_caller,
    result: CallResult,
    validation: ValidationResult,
    response_schema: dict | None,
    schema_path: str,
    target_class: str,
    extracted_files: dict,
    retry_attempts: int,
) -> tuple[CallResult, ValidationResult]:

    while not validation["valid"] and retry_attempts > 0:
        prompt_retry = prompt_fusion(
            Path(__file__).resolve().parents[1]
            / "prompt"
            / "repair_prompt.txt",
            response_schema,
            extracted_files,
            validation["errors"],
        )

        result = api_caller.call_api(
            prompt_retry,
            response_schema=response_schema,
        )

        validation = validate_answer(
            result["answer"],
            schema_path,
            target_class,
        )

        retry_attempts -= 1

    return result, validation
