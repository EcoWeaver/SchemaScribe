from typing import Any, TypedDict

from linkml.validator import validate


class SchemaError(TypedDict):
    path: str
    message: str


class ValidationResult(TypedDict):
    valid: bool
    errors: list[SchemaError]


# check the LLM answer against the LinkML schema (types, required, enums, rules)
def validate_answer(
    answer: Any, schema_path: str, target_class: str
) -> ValidationResult:

    if not isinstance(answer, dict):
        error = SchemaError(path="/", message="answer is not a JSON object")
        return ValidationResult(valid=False, errors=[error])

    report = validate(answer, schema_path, target_class)

    errors = []
    for result in report.results:
        message, _, path = result.message.rpartition(" in /")
        if not message:
            message, path = result.message, ""
        errors.append(SchemaError(path="/" + path, message=message))

    return ValidationResult(valid=not errors, errors=errors)
