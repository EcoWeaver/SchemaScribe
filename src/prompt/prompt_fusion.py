import json
from pathlib import Path

from validator.schema import SchemaError


def prompt_fusion(
    prompt_path: Path,
    schema: dict | str | None,
    files: dict,
    Validadedschema: list[SchemaError] | None = None,
) -> str:
    prompt = prompt_path.read_text(encoding="utf-8")

    if None:
        pass  # TODO => make an error that no
        # schema is provided or the class extrction had a mistake

    if not isinstance(schema, str):
        schema = json.dumps(schema, indent=2, ensure_ascii=False)

    invalid_classes = ""
    if Validadedschema is not None:
        invalid_classes = json.dumps(
            [error for error in Validadedschema], indent=2, ensure_ascii=False
        )

    return (
        f"{prompt}\n\n"
        f"Schema:\n\n{schema}\n\n"
        f"Invalidclasses:\n\n{invalid_classes}\n\n"
        f"Text:\n{files}"
    )
